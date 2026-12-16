"""SASRec veya HSTU eğitimi ve sırasız beş filmle kullanıcı bazlı doğrulama/test.

Eğitim puanlama dizilerini kullanır. Ayrı doğrulama ve test kullanıcılarından
yalnızca beş favori alınır. Çıktılar eski dağıtım ağırlıklarından ayrı tutulur.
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

from filmrec.config import INTERIM, ROOT, get_logger, params, write_json
from filmrec.models.metrics import to_csr
from filmrec.models.metrics import evaluate_ranking, paired_bootstrap

sys.path.insert(0, str(Path(__file__).resolve().parent))   # sasrec.py ve hstu.py bu klasorde
sys.path.insert(0, str(ROOT))
from deneyler.sinir_agi.besli import SEED, draw, holdout  # noqa: E402
from deneyler.bes_sirali.vektor import encode  # noqa: E402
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
    """Beş eşit ağırlıklı seçimi Perde ile aynı 120 dizilişte oku."""

    def __init__(self, model, cihaz):
        self.model, self.cihaz = model, cihaz

    @torch.inference_mode()
    def score(self, R_rows, self_idx=None):
        self.model.eval()
        if not np.all(np.diff(R_rows.indptr) == 5):
            raise ValueError("Her profil tam beş farklı seçim içermeli.")
        picks = torch.as_tensor(R_rows.indices.reshape(-1, 5), dtype=torch.long, device=self.cihaz)
        h = torch.cat([encode(self.model, batch) for batch in picks.split(24)])
        return (h @ self.model.film_vektorleri().T).float().cpu().numpy()


class Komsular:
    def __init__(self, graph):
        self.graph = graph

    def score(self, R_rows, self_idx=None):
        return (R_rows @ self.graph.T).toarray()


def evaluation_set(groups, n_film):
    picks, truth = draw(groups)
    users = np.arange(len(picks))
    inputs = pd.DataFrame({"user": users.repeat(5), "item": picks.ravel(), "rating": 1.0})
    targets = pd.DataFrame({"user": users, "item": truth}).explode("item").astype({"item": int})
    targets["rating"] = 4.0
    return to_csr(inputs, len(users), n_film), targets, users


def evaluate(model, profiles):
    result = evaluate_ranking(model, *profiles, k=10, rel_threshold=4.0, batch=256)
    # Sadece beş girdiden hesaplanan popülerlik eğitim kataloğunu temsil etmez.
    result.pop("head_share")
    return result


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
    if a.uzunluk < 5:
        ap.error("Beş seçim için --uzunluk en az 5 olmalı.")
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
    events = pd.read_parquet(INTERIM / "ratings.parquet", columns=["user", "item", "rating", "ts"])
    n_val, n_test = (100, 200) if deneme else (p["model"]["tune_users"], 10_000)
    fit, val, test = holdout(events, n_val, n_test)
    del events
    validation = evaluation_set(val, n_film)
    evaluation = evaluation_set(test, n_film)
    d_fit = Diziler(fit, n_kullanici)
    egitim_kullanicilari = np.flatnonzero(d_fit.uzunluk() >= 2)
    if deneme:
        egitim_kullanicilari = np.sort(rng.choice(egitim_kullanicilari, a.alt_kume, replace=False))
        fit = fit.loc[fit.user.isin(egitim_kullanicilari)]
    log.info("%d film | %d eğitim | %d doğrulama | %d test kullanıcısı", n_film,
             len(egitim_kullanicilari), len(val), len(test))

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

        v = evaluate(Puanlayici(model, cihaz), validation)["ndcg@10"]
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
    e = evaluate(Puanlayici(model, cihaz), evaluation)
    nn_kullanici = e.pop("per_user")
    log.info("TEST %s NDCG@10 = %.4f (en iyi epoch %d)", a.model, e["ndcg@10"], en_iyi_epoch)

    sonuc = {"model": a.model, "protocol": "unordered_five", "profile_seed": SEED,
             "train_users": len(egitim_kullanicilari), "validation_users": len(val),
             "ayarlar": {**ayar, "parti": a.parti, "lr": a.lr, "alt_kume": a.alt_kume},
             "cihaz": str(cihaz), "en_iyi_epoch": en_iyi_epoch, "val_ndcg@10": en_iyi, "test": e}

    # --- 5) Ayni kullanicilarda Item-KNN ile karsilastirma ------------------------------------------------
    if not a.knn_atla:
        from filmrec.models.similarity import compute_components, neighbor_graph
        train_matrix = to_csr(fit, n_kullanici, n_film)
        components = compute_components(train_matrix, None, None)
        knn = Komsular(neighbor_graph(components, k=50, shrink=100.0, gamma=0.0))
        k_e = evaluate(knn, evaluation)
        knn_kullanici = k_e.pop("per_user")
        sonuc["item_knn_test"] = k_e
        sonuc["bootstrap_model_eksi_knn"] = paired_bootstrap(nn_kullanici, knn_kullanici,
                                                             n=p["model"]["bootstrap"], seed=seed)
        log.info("Item-KNN NDCG@10 = %.4f | fark %+.4f", k_e["ndcg@10"], sonuc["bootstrap_model_eksi_knn"]["diff"])

    # --- 6) Kaydet ----------------------------------------------------------------------------------------
    cikis = KLASOR / "sonuclar_sirasiz" / (a.model + ("_deneme" if deneme else ""))
    cikis.mkdir(parents=True, exist_ok=True)
    write_json(cikis / "metrics.json", sonuc)
    pd.DataFrame(gecmis).to_csv(cikis / "gecmis.csv", index=False)
    torch.save({"ayar": ayar, "n_film": n_film, "agirliklar": en_iyi_durum}, cikis / "model.pt")
    log.info("Kaydedildi: %s", cikis)
    return 0


if __name__ == "__main__":
    sys.exit(main())
