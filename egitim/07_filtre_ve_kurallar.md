# 07 · Filtre ve veri kuralları (`filter.py`, `schemas.py`)

## Hedef

- k-core filtresinin neden **tekrar tekrar** uygulandığını anlamak
- Film ve kullanıcı kimliklerinin neden 0'dan yeniden numaralandığını öğrenmek
- Veri kurallarıyla (pandera) bozuk verinin nasıl durdurulduğunu görmek

## Benzetme: Kulüp üyeliği

Bir kitap kulübü kuruyorsun. Kural 1: Bir kitap en az 2 üye tarafından okunmuş olmalı, yoksa listeden çıkar.
Kural 2: Bir üye en az 2 kitap okumuş olmalı, yoksa kulüpten çıkar.

Bir kitap çıkınca bazı üyelerin okuduğu kitap sayısı 2'nin altına düşebilir; o üyeler de çıkar. Üyeler çıkınca
bazı kitapların okuyucu sayısı düşer; o kitaplar da çıkar... **Kimse çıkmayana kadar** tekrar edersin. İşte bu
**k-core** filtresidir.

## Elle deneyelim

| Kullanıcı | Filmler |
|---|---|
| 1 | 10, 20, 30 |
| 2 | 10, 20 |
| 3 | 10 |

Kural: film ≥ 2 puan, kullanıcı ≥ 2 puan.

- **Tur 1, filmler:** 10 (3 puan) ✓, 20 (2) ✓, 30 (1) ✗ → film 30 çıkar.
- **Tur 1, kullanıcılar:** 1 (artık 2 film) ✓, 2 (2) ✓, 3 (1) ✗ → kullanıcı 3 çıkar.
- **Tur 2:** Film 10 → 2 puan ✓, film 20 → 2 ✓. Kullanıcı 1 → 2 ✓, kullanıcı 2 → 2 ✓. Hiçbir şey çıkmadı: **dur**.

Gerçek çıktı (projenin `kcore` fonksiyonuyla):
```
   userId  movieId
0       1       10
1       1       20
3       2       10
4       2       20
[{'ratings': 4, 'films': 2, 'users': 2}, {'ratings': 4, 'films': 2, 'users': 2}]
```

Gerçek veride (`reports/filter/stats.json`) 3 tur sürdü:
- Tur 1: 13.176 film
- Tur 2: 4 film daha düştü (13.172)
- Tur 3: değişiklik yok

Sonuç: **24.639.412 puan, 13.172 film, 162.242 kullanıcı.**

---

## `filter.py` satır satır

```python
23 def ozet(puanlar):
28     return {"ratings": len(puanlar), "films": puanlar["movieId"].nunique(), "users": puanlar["userId"].nunique()}
```
- **Satır 28:** Satır sayısı = puan sayısı. `nunique()` = farklı değer sayısı. Aynı film 80 bin satırda geçse
  de bir kez sayılır.

```python
31 def kcore(puanlar, min_item, min_user):
40     turlar = []
41     while True:
42         onceki_satir = len(puanlar)
```
- **Satır 40:** Her turun sonucunu rapor için sakla.
- **Satır 41:** `while True`: Sonsuz döngü; içeride `return` ile çıkılacak.
- **Satır 42:** Bu tur başlamadan önceki satır sayısını hatırla.

```python
48         film_sayilari = puanlar["movieId"].value_counts()
49         iyi_filmler = film_sayilari[film_sayilari >= min_item].index
50         puanlar = puanlar[puanlar["movieId"].isin(iyi_filmler)]
```
- **Satır 48:** Her film kaç puan almış: `{296: 81491, 99999: 3, ...}`.
- **Satır 49:** Eşiği geçenleri seç ve `.index` ile yalnızca film numaralarını al.
- **Satır 50:** `isin`: Her satır için "filmi iyi filmler listesinde mi?" (True/False). Yalnızca True satırları tut.

```python
53         kullanici_sayilari = puanlar["userId"].value_counts()
54         iyi_kullanicilar = kullanici_sayilari[kullanici_sayilari >= min_user].index
55         puanlar = puanlar[puanlar["userId"].isin(iyi_kullanicilar)]
```
- **Satır 53–55:** Aynı işlem, kullanıcılar için.

```python
57         turlar.append(ozet(puanlar))
58         log.info("tur %d: %s", len(turlar), turlar[-1])
61         if len(puanlar) == onceki_satir:
62             return puanlar, turlar
```
- **Satır 57:** Tur sonucunu listeye ekle. `turlar[-1]` = listenin son elemanı.
- **Satır 61–62:** Bu turda hiç satır silinmediyse denge sağlandı: sonucu döndür.

```python
72     puanlar = pd.read_csv(RAW_DIR / "ratings.csv", engine="pyarrow",
73                           dtype={"userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"})
74     once = ozet(puanlar)
77     puanlar, turlar = kcore(puanlar, p["min_item_ratings"], p["min_user_ratings"])
```
- **Satır 72–74:** Ham puanları oku, filtre öncesi sayıları sakla.
- **Satır 77:** Filtreyi uygula. Eşikler `params.yaml`'dan: 50 ve 20.

### Yeniden numaralandırma

```python
85     user, user_ids = pd.factorize(puanlar["userId"], sort=True)
86     item, movie_ids = pd.factorize(puanlar["movieId"], sort=True)
```
- **Neden?** MovieLens film numaraları dağınık: 1, 2, 5, ..., 209171. Matriste sütun numarası olarak
  kullansaydık 209 bin sütunluk, çoğu boş bir matris olurdu. `factorize` farklı değerleri sıralar ve her birine
  0, 1, 2, ... numarası verir. Artık 13.172 film = 0..13171 sütun.
- `user`: her satırın yeni kullanıcı numarası; `user_ids`: yeni numaradan eski kimliğe dönüş tablosu
  (`user_ids[0]` = en küçük userId).
- Projede **"item"** her zaman bu yeni film numarasıdır (0..13171), **"movieId"** ise MovieLens'in orijinal numarası.

```python
92     ratings = pd.DataFrame({
93         "user": user.astype("int32"),
94         "item": item.astype("int32"),
95         "rating": puanlar["rating"].to_numpy(),
96         "ts": puanlar["timestamp"].to_numpy(),
97     })
98     ratings = ratings.sort_values(["user", "ts", "item"], kind="stable").reset_index(drop=True)
```
- **Satır 92–97:** Yeni numaralarla temiz bir tablo kur.
- **Satır 98:** Önce kullanıcıya, sonra zamana göre sırala. Her kullanıcının puanları eskiden yeniye dizilir.
  **Bölüm 10'daki zamana göre bölme bu sıraya güvenir.** `item` üçüncü anahtar: Aynı saniyede verilen iki
  puanın sırası her çalıştırmada aynı olsun. `kind="stable"` de aynı amaçla kullanılır.

```python
104    items = ratings.groupby("item")["rating"].agg(n_ratings="size", mean_rating="mean").reset_index()
105    items.insert(1, "movieId", movie_ids)
109    users = pd.DataFrame({"user": range(len(user_ids)), "userId": user_ids}).astype("int32")
```
- **Satır 104:** Her film için puan sayısı ve ortalama puan.
- **Satır 105:** Eski MovieLens numarasını 2. sütun olarak ekle (TMDB'ye bağlanmak için gerekecek).
- **Satır 109:** Kullanıcı dönüş tablosu.

```python
114    ratings, items, users = validate(ratings, RATINGS), validate(items, ITEMS_ML), validate(users, USERS)
119    ratings.to_parquet(INTERIM / "ratings.parquet", index=False)
```
- **Satır 114:** Kaydetmeden önce kurallara uyuyor mu kontrol et (aşağıda).
- **Satır 119:** Parquet olarak kaydet. **Parquet** sıkıştırılmış ve sütun tabanlı bir biçim: CSV'den hem çok
  daha küçük hem çok daha hızlı okunur.

---

## `schemas.py`: Veri kuralları

**Benzetme:** Fabrikada her bandın sonunda bir kalite kontrol görevlisi durur. Bozuk ürün bir sonraki banda
geçemez. `pandera` bu görevlidir.

```python
8  TS_MIN = 788_918_400      # 1995-01-01 UTC
9  TS_MAX = 1_577_836_799    # 2019-12-31 UTC
```
- **Satır 8–9:** Zaman damgasının alabileceği en küçük ve en büyük değer. `_` sayıyı okumayı kolaylaştırır;
  Python onu yok sayar.

```python
11 RATINGS = DataFrameSchema(
12     {
13         "user": Column("int32", Check.ge(0)),
14         "item": Column("int32", Check.ge(0)),
15         "rating": Column("float32", [Check.in_range(0.5, 5.0), Check(lambda s: ((s * 2) % 1 == 0).all(),
16                                                                        error="puanlar 0.5 adimli olmali")]),
17         "ts": Column("int64", Check.in_range(TS_MIN, TS_MAX)),
18     },
19     unique=["user", "item"],
20     strict=True,
```
- **Satır 13:** `user` sütunu `int32` türünde olmalı ve ≥ 0 (`ge` = greater or equal).
- **Satır 15–16:** Puan 0,5–5 arasında olmalı **ve** 0,5'in katı olmalı. Hile: Puanı 2 ile çarparsan tamsayı
  olmalı (3,5 × 2 = 7 ✓; 3,3 × 2 = 6,6 ✗). `% 1` = "1'e bölümünden kalan", yani ondalık kısım.
- **Satır 19:** Aynı (kullanıcı, film) çifti iki kez olamaz.
- **Satır 20:** `strict=True`: Bu 4 sütun dışında sütun olamaz.

```python
74 def validate(df, schema: pa.DataFrameSchema):
76     return schema.validate(df, lazy=True)
```
- **Satır 76:** `lazy=True`: İlk hatada durma, **bütün** hataları topla ve hepsini birlikte göster.

## Çalıştır

```bash
.venv/bin/python -m filmrec.data.filter
```
Çıktı (son satırlar):
```
INFO filter | tur 1: {'ratings': 24639608, 'films': 13176, 'users': 162242}
INFO filter | tur 2: {'ratings': 24639412, 'films': 13172, 'users': 162242}
INFO filter | tur 3: {'ratings': 24639412, 'films': 13172, 'users': 162242}
INFO filter | Bitti: {'ratings': 24639412, 'films': 13172, 'users': 162242}
```

## Kendini dene

1. k-core filtresi neden tek turda bitmez?
2. "item" ile "movieId" arasındaki fark ne?
3. Puan tablosu neden kullanıcı ve zamana göre sıralanıp kaydediliyor?
4. Puanı 3,3 olan bir satır hangi kurala takılır?
5. `strict=True` olmasa ne tür bir hata gözden kaçabilirdi?
