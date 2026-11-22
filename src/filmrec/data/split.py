"""V7 - Zamana dayali bolme: puanlari egitim (fit), dogrulama (val) ve test olarak ayirir.

Neden boluyoruz?
  Modeli egittigimiz veriyle test edersek sinav sorularini onceden vermis oluruz. Bu yuzden:
    fit  (~%72) : model benzerlikleri buradan ogrenir                       (ders kitabi)
    val  (~%8)  : ayar secimi; 72 ayar denemesi burada yarisir               (deneme sinavlari)
    test (~%20) : en sonda BIR KEZ olculur; raporladigimiz sonuclar buradan  (final sinavi)

Neden zamana gore?
  Her kullanicinin puanlari eskiden yeniye dizilir ve cizgi soyle kesilir:
      [ ---------- fit ---------- | val | ---- test ---- ]
       en eski                                    en yeni
  Model gecmisi gorur, gelecegi tahmin eder; gercek kullanimla ayni durum. Rastgele bolseydik model kullanicinin
  gelecekteki puanlarini gorup gecmisini "tahmin ederdi" (sizinti) ve sonuclar sahte bicimde iyi cikardi.

Ek olarak:
  eval_users : testte kullanilan rastgele 10.000 kullanici (162 bin kisinin hepsini test etmek cok yavas;
               anket mantigi). seed sayesinde her calistirmada ve her modelde ayni 10.000 kisi.
  cold_items : yeni-film deneyi icin egitimden tamamen saklanacak filmlerin %5'i (658 film).

Cikti: data/processed/ratings_{fit,val,test}.parquet, eval_users.parquet, cold_items.parquet
       reports/split/stats.json
"""
import sys
import numpy as np
import pandas as pd
from filmrec.config import INTERIM, PROCESSED, REPORTS, get_logger, params, write_json
from filmrec.data.schemas import SPLIT, validate

# Terminale "split | ..." etiketiyle mesaj yazan kayitci
log = get_logger("split")


def temporal_split(puanlar, test_frac, val_frac):
    """Her puan satirina "fit", "val" ya da "test" etiketi verir.

    puanlar her kullanici icinde eskiden yeniye sirali olmali (filter.py boyle kaydediyor).

    Ornek: 10 film puanlamis bir kullanici, test_frac=0.2, val_frac=0.1
        test = en yeni %20                 -> 2 film   (sira 8, 9)
        kalan 8'in en yeni %10'u = 0.8      -> en az 1 kurali ile 1 film (sira 7)
        geri kalan                          -> 7 film fit (sira 0..6)
    """
    # Her satira: bu kullanicinin toplam kac puani var? (value_counts sayar, map her satira yazar)
    #   user 7 -> 10, user 7 -> 10, ... (kullanicinin her satirinda ayni sayi)
    toplam = puanlar["user"].map(puanlar["user"].value_counts()).to_numpy()

    # Her satira: bu, kullanicinin kacinci puani? cumcount() her kullanicinin satirlarini 0, 1, 2, ... diye numaralar.
    # Tablo eskiden yeniye sirali oldugu icin 0 = en eski puan, toplam-1 = en yeni puan.
    sira = puanlar.groupby("user").cumcount().to_numpy()

    # Kac puan test'e, kac puan val'e gidecek? floor = asagi yuvarla; maximum(1, ...) = en az 1 tane olsun
    # (boylece az puanli kullanicilarin da test ve val puani olur).
    n_test = np.maximum(1, np.floor(toplam * test_frac)).astype(int)
    n_kalan = toplam - n_test                       # test disinda kalanlar (fit + val)
    n_val = np.maximum(1, np.floor(n_kalan * val_frac)).astype(int)

    # Herkese once "fit" yaz, sonra sondakilerin uzerine "val" ve "test" yaz.
    #   sira >= n_kalan - n_val  -> son (n_val + n_test) puan  -> once hepsi "val" olur
    #   sira >= n_kalan          -> son n_test puan            -> bunlar "test" ile ezilir
    etiket = np.full(len(puanlar), "fit", dtype=object)
    etiket[sira >= n_kalan - n_val] = "val"
    etiket[sira >= n_kalan] = "test"
    return pd.Series(etiket, index=puanlar.index)


def main():
    # params.yaml > split: {"test_frac": 0.2, "val_frac": 0.1, "cold_item_frac": 0.05, "eval_users": 10000}
    p = params()["split"]

    # --- 1) Filtrelenmis puanlari oku (filter.py zaten kullanici + zaman sirasina gore kaydetti) -----------
    puanlar = pd.read_parquet(INTERIM / "ratings.parquet")

    # --- 2) Etiketle ve uc parcaya ayir --------------------------------------------------------------------
    etiket = temporal_split(puanlar, p["test_frac"], p["val_frac"])
    # parcalar = {"fit": tablo, "val": tablo, "test": tablo}. validate her parcayi schemas.py kurallariyla denetler.
    parcalar = {ad: validate(puanlar[etiket == ad].reset_index(drop=True), SPLIT) for ad in ("fit", "val", "test")}
    fit, val, test = parcalar["fit"], parcalar["val"], parcalar["test"]

    # --- 3) Sizinti kontrolu: her kullanicida  fit'in en yenisi <= val'in en eskisi  ve  val <= test  mi? -----
    # groupby("user")["ts"].max() = her kullanicinin o parcadaki en yeni puan zamani; min() = en eski.
    # Her kullanicinin uc parcada da puani oldugu icin uc tablo ayni kullanicilari ayni sirada icerir
    # ve dogrudan karsilastirilabilir. sum() = kac kullanicida kural bozuluyor.
    fit_val_sizinti = int((fit.groupby("user")["ts"].max() > val.groupby("user")["ts"].min()).sum())
    val_test_sizinti = int((val.groupby("user")["ts"].max() > test.groupby("user")["ts"].min()).sum())
    if fit_val_sizinti or val_test_sizinti:
        log.error("Zaman sizintisi: fit>val %d kullanici, val>test %d kullanici", fit_val_sizinti, val_test_sizinti)
        return 1  # 1 = hata; DVC asamayi basarisiz sayar ve pipeline durur

    # --- 4) Rastgele secimler (seed sabit -> her calistirmada ayni secim) -----------------------------------
    rng = np.random.default_rng(params()["seed"])

    # 4a) Degerlendirme kullanicilari: test'i olan kullanicilardan rastgele 10.000 kisi (replace=False: tekrarsiz)
    test_kullanicilari = np.sort(test["user"].unique())
    eval_users = np.sort(rng.choice(test_kullanicilari, size=min(p["eval_users"], len(test_kullanicilari)),
                                    replace=False))

    # 4b) Yeni-film deneyi icin saklanacak filmler: tum filmlerin %5'i (13.172 x 0.05 = 658 film)
    #     Bu filmler sonraki asamalarda egitimden tamamen cikarilir; model onlari "hic gormemis" olur.
    n_film = int(puanlar["item"].max()) + 1
    cold = np.sort(rng.choice(n_film, size=int(p["cold_item_frac"] * n_film), replace=False))

    # --- 5) Kaydet ------------------------------------------------------------------------------------------
    PROCESSED.mkdir(parents=True, exist_ok=True)
    for ad, tablo in parcalar.items():
        tablo.to_parquet(PROCESSED / f"ratings_{ad}.parquet", index=False)
    pd.DataFrame({"user": eval_users.astype("int32")}).to_parquet(PROCESSED / "eval_users.parquet", index=False)
    pd.DataFrame({"item": cold.astype("int32")}).to_parquet(PROCESSED / "cold_items.parquet", index=False)

    # --- 6) Rapor -------------------------------------------------------------------------------------------
    write_json(REPORTS / "split" / "stats.json", {
        "params": p,
        "sizes": {ad: len(tablo) for ad, tablo in parcalar.items()},                 # kac puan
        "shares": {ad: len(tablo) / len(puanlar) for ad, tablo in parcalar.items()},  # toplamin yuzde kaci
        "users_with_test": len(test_kullanicilari),
        "eval_users": len(eval_users),
        "cold_items": len(cold),
        "leakage_users": {"fit_after_val": fit_val_sizinti, "val_after_test": val_test_sizinti},  # ikisi de 0 olmali
    })
    log.info("fit %s | val %s | test %s | eval kullanici %d | saklanan film %d", f"{len(fit):,}",
             f"{len(val):,}", f"{len(test):,}", len(eval_users), len(cold))
    return 0


# Dosya dogrudan calistirilirsa main()'i cagir; testler temporal_split'i import ettiginde calistirma.
if __name__ == "__main__":
    sys.exit(main())
