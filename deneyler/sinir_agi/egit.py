"""Sirali sinir agi deneyi: SASRec ya da HSTU'yu egitir ve KNN ile AYNI kosullarda olcer.

Kullanim (proje kok klasorunden):
    python deneyler/sinir_agi/egit.py --model sasrec
    python deneyler/sinir_agi/egit.py --model hstu
    python deneyler/sinir_agi/egit.py --model sasrec --kucuk      # birkac dakikalik deneme (kod calisiyor mu?)

Adil karsilastirma icin KNN ile ortak olanlar:
  - ayni zamana dayali bolme (fit / val / test), ayni 10.000 test kullanicisi, ayni 5.000 ayar kullanicisi
  - ayni olcum fonksiyonu: filmrec.models.metrics.evaluate_ranking (NDCG@10, ilgili = puan >= 4)
  - ayar secimi yalnizca dogrulamada (val); test en sonda BIR KEZ olculur

Akis:
  1) Egitim: model YALNIZCA fit puanlariyla egitilir. Her epoch sonunda val'de NDCG@10 olculur; en iyi epoch
     saklanir, "sabir" kadar epoch iyilesme olmazsa egitim durur (erken durdurma).
  2) Test: en iyi agirliklarla, kullanicinin fit + val gecmisine bakilarak test puanlari tahmin edilir
     (KNN de fit + val ile egitilip test'te olculuyor).
  3) Karsilastirma: ayni kullanicilarda Item-KNN de hesaplanir ve eslesik bootstrap ile fark test edilir.

Cikti: deneyler/sinir_agi/sonuclar/<model>/{metrics.json, gecmis.csv, model.pt}
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

from filmrec.config import INTERIM, PROCESSED, REPORTS, get_logger, params, read_json, write_json
from filmrec.models.data_io import matrices
from filmrec.models.metrics import evaluate_ranking, paired_bootstrap

sys.path.insert(0, str(Path(__file__).resolve().parent))   # sasrec.py ve hstu.py bu klasorde
from hstu import HSTU  # noqa: E402
from sasrec import SASRec  # noqa: E402

KLASOR = Path(__file__).resolve().parent
log = get_logger("sinir_agi")


# ----------------------------------------------------------------------------------------- veri: diziler
class Diziler:
    """Her kullanicinin filmleri eskiden yeniye, tek uzun dizide. ptr[u]:ptr[u+1] = u kullanicisinin dilimi."""

    def __init__(self, df: pd.DataFrame, n_kullanici: int):
        # df kullaniciya gore sirali ve her kullanici icinde eskiden yeniye olmali
        self.film = df["item"].to_numpy(np.int64) + 1          # 0 bosluk icin ayrildi
        self.zaman = df["ts"].to_numpy(np.int64)
        self.ptr = np.searchsorted(df["user"].to_numpy(), np.arange(n_kullanici + 1))

    def uzunluk(self) -> np.ndarray:
        return np.diff(self.ptr)

    def son(self, kullanicilar, L: int) -> tuple[np.ndarray, np.ndarray]:
        """Her kullanicinin son L filmi, saga yasli (en yeni film son konumda)."""
        X = np.zeros((len(kullanicilar), L), np.int64)
        T = np.zeros((len(kullanicilar), L), np.int64)
        for r, u in enumerate(kullanicilar):
            a, b = self.ptr[u], self.ptr[u + 1]
            a = max(a, b - L)
            X[r, L - (b - a):] = self.film[a:b]
            T[r, L - (b - a):] = self.zaman[a:b]
        return X, T

    def egitim_partisi(self, kullanicilar, L: int, rng) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Girdi ve hedef: hedef, girdinin bir adim kaydirilmisi ("her konumda siradaki film").

        Dizisi L+1'den uzun kullanicilarda her seferinde rastgele bir L+1'lik pencere secilir; boylece cok film
        puanlamis kullanicilarin eski gecmisi de egitimde kullanilir.
        """
        X = np.zeros((len(kullanicilar), L), np.int64)
        Y = np.zeros((len(kullanicilar), L), np.int64)
        T = np.zeros((len(kullanicilar), L), np.int64)
        for r, u in enumerate(kullanicilar):
            a, b = self.ptr[u], self.ptr[u + 1]
            m = min(L, b - a - 1)                         # girdi uzunlugu
            s = a + rng.integers(0, (b - a - 1) - m + 1)  # pencere baslangici
            X[r, L - m:] = self.film[s:s + m]
            Y[r, L - m:] = self.film[s + 1:s + m + 1]
            T[r, L - m:] = self.zaman[s:s + m]
        return X, Y, T


class Puanlayici:
    """evaluate_ranking'in bekledigi arayuz: score(R_satirlari, self_idx) -> (kullanici x film) skor matrisi."""

    def __init__(self, model, diziler: Diziler, L: int, cihaz: torch.device):
        self.model, self.diziler, self.L, self.cihaz = model, diziler, L, cihaz

    @torch.no_grad()
    def score(self, R_rows, self_idx=None) -> np.ndarray:
        self.model.eval()
        X, T = self.diziler.son(self_idx, self.L)
        X, T = torch.from_numpy(X).to(self.cihaz), torch.from_numpy(T).to(self.cihaz)
        with oto_hassasiyet(self.cihaz):
            h = self.model(X, T)[:, -1]                       # son konum = "siradaki film" tahmini
            s = h @ self.model.film_vektorleri().T
        return s.float().cpu().numpy()


def oto_hassasiyet(cihaz: torch.device):
    """NVIDIA kartlarda bfloat16 karisik hassasiyet: ~2 kat hiz, yari bellek. Diger cihazlarda kapali."""
    return torch.autocast("cuda", dtype=torch.bfloat16, enabled=cihaz.type == "cuda")


def cihaz_sec(istek: str) -> torch.device:
    if istek != "otomatik":
        return torch.device(istek)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


# ----------------------------------------------------------------------------------------- ana akis
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", choices=["sasrec", "hstu"], required=True)
    ap.add_argument("--uzunluk", type=int, default=200, help="modelin gordugu en fazla film (son L puan)")
    ap.add_argument("--boyut", type=int, default=128, help="film vektoru boyutu")
    ap.add_argument("--katman", type=int, default=2)
    ap.add_argument("--kafa", type=int, default=2, help="dikkat basligi sayisi")
    ap.add_argument("--dropout", type=float, default=0.2)
    ap.add_argument("--parti", type=int, default=128, help="adim basina kullanici (GPU bellegi yetmezse dusur)")
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--max-epoch", type=int, default=100)
    ap.add_argument("--sabir", type=int, default=5, help="iyilesmeden kac epoch sonra dursun")
    ap.add_argument("--cihaz", default="otomatik", help="otomatik | cuda | mps | cpu")
    ap.add_argument("--knn-atla", action="store_true", help="Item-KNN karsilastirmasini yapma")
    ap.add_argument("--kucuk", action="store_true", help="hizli deneme: 3.000 kullanici, kucuk model, 2 epoch")
    ap.add_argument("--alt-kume", type=int, default=0,
                    help="yalnizca bu kadar rastgele kullaniciyla egit, 1.000 kullanicida olc (hizli deneme)")
    a = ap.parse_args()

    p, seed = params(), params()["seed"]
    rel = p["model"]["rel_threshold"]
    if a.kucuk:
        a.uzunluk, a.boyut, a.max_epoch, a.knn_atla, a.alt_kume = 50, 32, 2, True, 3000
    deneme = a.alt_kume > 0
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    cihaz = cihaz_sec(a.cihaz)
    log.info("Cihaz: %s%s", cihaz, f" ({torch.cuda.get_device_name()})" if cihaz.type == "cuda" else "")

    # --- 1) Veri ------------------------------------------------------------------------------------------
    n_kullanici = len(pd.read_parquet(INTERIM / "users.parquet", columns=["user"]))
    n_film = len(pd.read_parquet(INTERIM / "items_ml.parquet", columns=["item"]))
    fit = pd.read_parquet(PROCESSED / "ratings_fit.parquet")
    val = pd.read_parquet(PROCESSED / "ratings_val.parquet")
    test = pd.read_parquet(PROCESSED / "ratings_test.parquet")
    eval_users = pd.read_parquet(PROCESSED / "eval_users.parquet")["user"].to_numpy()
    # train.py ile ayni secim: ayni tohumla eval kullanicilarindan 5.000 ayar kullanicisi
    tune_users = np.sort(np.random.default_rng(seed).choice(eval_users, size=p["model"]["tune_users"],
                                                             replace=False))
    # fit + val: fit her kullanicida val'den once geldigi icin kullaniciya gore kararli siralama zamani korur
    fit_val = pd.concat([fit, val], ignore_index=True).sort_values("user", kind="stable")

    d_fit, d_fv = Diziler(fit, n_kullanici), Diziler(fit_val, n_kullanici)
    R_fit, _ = matrices(fit, n_kullanici, n_film)
    R_fv, T_fv = matrices(fit_val, n_kullanici, n_film)
    egitim_kullanicilari = np.flatnonzero(d_fit.uzunluk() >= 2)
    if deneme:
        egitim_kullanicilari = np.sort(rng.choice(egitim_kullanicilari, a.alt_kume, replace=False))
        tune_users, eval_users = tune_users[:1000], eval_users[:1000]
    log.info("%d film | %s egitim kullanicisi | %d ayar | %d test kullanicisi", n_film,
             f"{len(egitim_kullanicilari):,}", len(tune_users), len(eval_users))

    # --- 2) Model -----------------------------------------------------------------------------------------
    Sinif = SASRec if a.model == "sasrec" else HSTU
    ayar = {"uzunluk": a.uzunluk, "boyut": a.boyut, "katman": a.katman, "kafa": a.kafa, "dropout": a.dropout}
    model = Sinif(n_film, **ayar).to(cihaz)
    log.info("%s: %s parametre", a.model, f"{sum(t.numel() for t in model.parameters()):,}")
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)

    # --- 3) Egitim + erken durdurma -----------------------------------------------------------------------
    gecmis, en_iyi, en_iyi_epoch, en_iyi_durum, kotu = [], -1.0, 0, None, 0
    for epoch in range(1, a.max_epoch + 1):
        model.train()
        t0, kayiplar = time.time(), []
        sira = rng.permutation(egitim_kullanicilari)
        for i in range(0, len(sira), a.parti):
            parti = d_fit.egitim_partisi(sira[i:i + a.parti], a.uzunluk, rng)
            X, Y, T = (torch.from_numpy(m).to(cihaz) for m in parti)
            with oto_hassasiyet(cihaz):
                h = model(X, T)
                hedef = Y > 0                                   # bosluk konumlarinda kayip yok
                # Tam softmax: her konumda 13 bin filmin HEPSI arasindan dogru filmi secmeyi ogrenir (CE kaybi).
                logit = h[hedef] @ model.film_vektorleri().T
            kayip = F.cross_entropy(logit.float(), Y[hedef] - 1)
            opt.zero_grad(set_to_none=True)
            kayip.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            kayiplar.append(kayip.item())

        v = evaluate_ranking(Puanlayici(model, d_fit, a.uzunluk, cihaz), R_fit, val, tune_users, k=10,
                             rel_threshold=rel)["ndcg@10"]
        sure = time.time() - t0
        gecmis.append({"epoch": epoch, "kayip": float(np.mean(kayiplar)), "val_ndcg": v, "sure_sn": sure})
        log.info("epoch %3d | kayip %.4f | val NDCG@10 %.4f | %.0f sn", epoch, np.mean(kayiplar), v, sure)
        if v > en_iyi:
            # clone(): CPU'da .cpu() kopya yapmaz; egitim devam ederken saklanan agirliklar degismesin
            en_iyi, en_iyi_epoch, kotu = v, epoch, 0
            en_iyi_durum = {k: t.detach().cpu().clone() for k, t in model.state_dict().items()}
        else:
            kotu += 1
            if kotu >= a.sabir:
                log.info("%d epoch iyilesme yok: erken durdurma", a.sabir)
                break

    # --- 4) Test (BIR KEZ) --------------------------------------------------------------------------------
    model.load_state_dict(en_iyi_durum)
    e = evaluate_ranking(Puanlayici(model, d_fv, a.uzunluk, cihaz), R_fv, test, eval_users, k=10, rel_threshold=rel)
    nn_kullanici = e.pop("per_user")
    log.info("TEST %s NDCG@10 = %.4f (en iyi epoch %d)", a.model, e["ndcg@10"], en_iyi_epoch)

    sonuc = {"model": a.model, "ayarlar": {**ayar, "parti": a.parti, "lr": a.lr, "alt_kume": a.alt_kume},
             "cihaz": str(cihaz), "en_iyi_epoch": en_iyi_epoch, "val_ndcg@10": en_iyi, "test": e}

    # --- 5) Ayni kullanicilarda Item-KNN ile karsilastirma ------------------------------------------------
    if not a.knn_atla:
        from filmrec.models.knn import ItemKNN
        from filmrec.models.similarity import compute_components
        cf = read_json(REPORTS / "train" / "best_params.json")["best_cf"]
        log.info("Item-KNN hesaplaniyor (k=%d, lambda=%g, tau=%s)", cf["k"], cf["shrink"], cf["tau"])
        C = compute_components(R_fv, None, None)
        knn = ItemKNN(C, k=cf["k"], shrink=cf["shrink"], gamma=0.0, tau=cf["tau"]).fit(R_fv, ts=T_fv)
        k_e = evaluate_ranking(knn, R_fv, test, eval_users, k=10, rel_threshold=rel)
        knn_kullanici = k_e.pop("per_user")
        sonuc["item_knn_test"] = k_e
        sonuc["bootstrap_model_eksi_knn"] = paired_bootstrap(nn_kullanici, knn_kullanici,
                                                             n=p["model"]["bootstrap"], seed=seed)
        log.info("Item-KNN NDCG@10 = %.4f | fark %+.4f", k_e["ndcg@10"], sonuc["bootstrap_model_eksi_knn"]["diff"])

    # --- 6) Kaydet ----------------------------------------------------------------------------------------
    cikis = KLASOR / "sonuclar" / (a.model + ("_deneme" if deneme else ""))
    cikis.mkdir(parents=True, exist_ok=True)
    write_json(cikis / "metrics.json", sonuc)
    pd.DataFrame(gecmis).to_csv(cikis / "gecmis.csv", index=False)
    torch.save({"ayar": ayar, "n_film": n_film, "agirliklar": en_iyi_durum}, cikis / "model.pt")
    log.info("Kaydedildi: %s", cikis)
    return 0


if __name__ == "__main__":
    sys.exit(main())
