"""V3 - Filtreleme: az puanli filmleri ve az film puanlamis kullanicilari atar, kimlikleri 0'dan numaralar.

Neden filtreliyoruz?
  KNN iki filmi "ikisini birden puanlayan kisilere" bakarak karsilastirir. 5 kisinin puanladigi bir filmin
  baska bir filmle ortak izleyicisi ya hic yoktur ya da 1-2 kisidir; bu kadar az kisiden cikan "benzerlik"
  tesaduftur. Bu yuzden en az 50 puan almis filmleri tutuyoruz (esik secimi: reports/explore/stats.json).

Cikti:
  data/interim/ratings.parquet   user, item, rating, ts   (her kullanicinin puanlari eskiden yeniye)
  data/interim/items_ml.parquet  item, movieId, n_ratings, mean_rating
  data/interim/users.parquet     user, userId
  reports/filter/stats.json      filtre oncesi/sonrasi sayilar ve tur tur degisim
"""
import sys
import pandas as pd
from filmrec.config import INTERIM, RAW_DIR, REPORTS, get_logger, params, write_json
from filmrec.data.schemas import ITEMS_ML, RATINGS, USERS, validate

# Terminale "filter | ..." etiketiyle mesaj yazan kayitci
log = get_logger("filter")


def ozet(puanlar):
    """Tablodaki puan (satir), film ve kullanici sayisini sozluk olarak dondurur.

    nunique() = farkli deger sayisi. Ayni film 80 bin satirda gecse de 1 kez sayilir.
    """
    return {"ratings": len(puanlar), "films": puanlar["movieId"].nunique(), "users": puanlar["userId"].nunique()}


def kcore(puanlar, min_item, min_user):
    """Az puanli filmleri ve az film puanlamis kullanicilari, silinecek kimse kalmayana kadar tekrar tekrar atar.

    Neden tekrar? Iki kural birbirini etkiler:
      - Bir film silinince onu puanlamis bazi kullanicilar 20 filmin altina dusebilir.
      - Bir kullanici silinince de bazi filmler 50 puanin altina dusebilir.
    Bu yuzden bir turda hicbir satir silinmeyene kadar iki kurali sirayla uygulariz.
    Bizim veride 3 tur suruyor: 1. turda buyuk kesim, 2. turda 4 film daha duser, 3. turda degisiklik olmaz.
    """
    turlar = []  # her turun sonundaki sayilari raporda gostermek icin sakliyoruz
    while True:
        onceki_satir = len(puanlar)

        # 1) Filmler: value_counts() her filmin kac puan aldigini sayar  ->  {296: 81491, 99999: 3, ...}
        #    Bu listeden esigi gecenleri secip .index ile film kimliklerini aliyoruz.
        #    isin(...) her puan satiri icin "bu satirin filmi iyi filmler listesinde mi?" diye sorar (True/False);
        #    puanlar[...] yalnizca True olan satirlari tutar.
        film_sayilari = puanlar["movieId"].value_counts()
        iyi_filmler = film_sayilari[film_sayilari >= min_item].index
        puanlar = puanlar[puanlar["movieId"].isin(iyi_filmler)]

        # 2) Kullanicilar: ayni islem, bu sefer "kac filme puan vermis?" sorusuyla
        kullanici_sayilari = puanlar["userId"].value_counts()
        iyi_kullanicilar = kullanici_sayilari[kullanici_sayilari >= min_user].index
        puanlar = puanlar[puanlar["userId"].isin(iyi_kullanicilar)]

        turlar.append(ozet(puanlar))
        log.info("tur %d: %s", len(turlar), turlar[-1])

        # 3) Bu turda hicbir satir silinmediyse denge saglandi: sonucu dondur ve dur
        if len(puanlar) == onceki_satir:
            return puanlar, turlar


def main():
    # params.yaml > filter bolumu: {"min_item_ratings": 50, "min_user_ratings": 20}
    p = params()["filter"]

    # --- 1) Ham puanlari oku -------------------------------------------------------------------------------
    # dtype: sayilari 64 yerine 32 bit sakla (bellek yariya iner; kimlikler zaten 32 bite sigiyor).
    # engine="pyarrow": cok cekirdekli, hizli okuyucu (678 MB'lik dosya saniyeler icinde yuklenir).
    puanlar = pd.read_csv(RAW_DIR / "ratings.csv", engine="pyarrow",
                          dtype={"userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"})
    once = ozet(puanlar)  # filtre oncesi sayilar (rapor icin)

    # --- 2) Filtrele: film >= 50 puan, kullanici >= 20 film ------------------------------------------------
    puanlar, turlar = kcore(puanlar, p["min_item_ratings"], p["min_user_ratings"])

    # --- 3) Kimlikleri 0'dan numarala ----------------------------------------------------------------------
    # MovieLens kimlikleri daginik: 1, 2, 5, ..., 209171. Ileride kuracagimiz matriste satir = kullanici,
    # sutun = film olacak ve numaralar 0'dan bosluksuz gitmeli (yoksa 209 bin sutunluk, cogu bos bir matris olur).
    # factorize(sort=True): farkli kimlikleri kucukten buyuge dizer ve her satira kimliginin sirasini yazar.
    #   user = her satirin yeni kullanici numarasi (0, 1, 2, ...)
    #   user_ids = sira -> eski kimlik tablosu (user_ids[0] = en kucuk userId)
    user, user_ids = pd.factorize(puanlar["userId"], sort=True)
    item, movie_ids = pd.factorize(puanlar["movieId"], sort=True)

    # --- 4) Puan tablosu: her kullanicinin puanlari eskiden yeniye ----------------------------------------
    # Siralama: once kullanici, sonra zaman. Zamana dayali bolme (split) "her kullanicinin son %20'si test"
    # derken bu siraya guveniyor. item ucuncu anahtar: ayni saniyede verilen iki puanin sirasini sabitler,
    # boylece her calistirmada ayni dosya cikar. kind="stable" de ayni amacla: esit satirlarin sirasi korunur.
    ratings = pd.DataFrame({
        "user": user.astype("int32"),
        "item": item.astype("int32"),
        "rating": puanlar["rating"].to_numpy(),
        "ts": puanlar["timestamp"].to_numpy(),  # puanin verildigi an (Unix saniyesi)
    })
    ratings = ratings.sort_values(["user", "ts", "item"], kind="stable").reset_index(drop=True)

    # --- 5) Film tablosu ve kullanici tablosu ---------------------------------------------------------------
    # Film tablosu: her film icin kac puan almis (n_ratings) ve ortalama puani (mean_rating).
    # groupby("item") ayni filmin satirlarini gruplar; agg(...) her grup icin istenen ozetleri hesaplar.
    # reset_index() "item"i tekrar normal bir sutun yapar; insert eski MovieLens kimligini 2. sutuna koyar.
    items = ratings.groupby("item")["rating"].agg(n_ratings="size", mean_rating="mean").reset_index()
    items.insert(1, "movieId", movie_ids)
    items = items.astype({"item": "int32", "movieId": "int32", "n_ratings": "int64", "mean_rating": "float32"})

    # Kullanici tablosu: yeni numara <-> eski MovieLens kimligi (gerekirse geri cevirmek icin)
    users = pd.DataFrame({"user": range(len(user_ids)), "userId": user_ids}).astype("int32")

    # --- 6) Kontrol ve kaydet ------------------------------------------------------------------------------
    # validate: tablolari schemas.py'deki kurallara gore denetler (sutun tipleri, puan 0.5-5 araliginda mi,
    # bos deger var mi...). Bir kural bozulursa pipeline burada hata verip durur.
    ratings, items, users = validate(ratings, RATINGS), validate(items, ITEMS_ML), validate(users, USERS)

    # parquet: sikistirilmis, sutun tabanli dosya bicimi; CSV'den cok daha kucuk ve hizli okunur.
    # index=False: pandas'in satir numaralarini dosyaya ayri bir sutun olarak yazma.
    INTERIM.mkdir(parents=True, exist_ok=True)
    ratings.to_parquet(INTERIM / "ratings.parquet", index=False)
    items.to_parquet(INTERIM / "items_ml.parquet", index=False)
    users.to_parquet(INTERIM / "users.parquet", index=False)

    # --- 7) Rapor: ne kadar veri kaldi? ---------------------------------------------------------------------
    # kept_share: korunan oran (ornegin films 0.22 = filmlerin %22'si kaldi; ratings 0.986 = puanlarin %98,6'si)
    # sparsity_after: filtre sonrasi kullanici x film tablosunun bos orani
    sonra = ozet(puanlar)
    write_json(REPORTS / "filter" / "stats.json", {
        "params": p,
        "before": once,
        "after": sonra,
        "kept_share": {k: sonra[k] / once[k] for k in once},
        "rounds": turlar,
        "sparsity_after": 1 - sonra["ratings"] / (sonra["films"] * sonra["users"]),
    })
    log.info("Bitti: %s", sonra)
    return 0  # 0 = basarili; DVC asamanin bittigini buradan anlar


# Dosya dogrudan calistirilirsa (python -m filmrec.data.filter) main()'i cagir;
# baska bir dosyadan import edilirse (ornegin testler kcore'u alir) calistirma.
if __name__ == "__main__":
    sys.exit(main())
