# 09 · TMDB ve tek katalog (`tmdb.py`, `tmdb_ml.py`, `tmdb_new.py`, `merge.py`)

## Hedef

- Bir web API'sinden güvenli ve kibar biçimde veri çekmeyi öğrenmek
- 2020–2026 yeni filmlerinin nasıl bulunduğunu görmek
- Farklı kaynakları tek bir film tablosunda birleştirmek

## Benzetme

MovieLens bize **kimin neyi sevdiğini** söylüyor ama afiş, Türkçe özet, fragman yok. TMDB (The Movie Database)
filmlerin **ansiklopedisi**. Kütüphaneye gidip her film için ansiklopediye bakıyoruz:
- Aynı soruyu iki kez sormamak için cevapları defterimize yazıyoruz (**önbellek**, cache).
- Kütüphaneci "çok hızlı soruyorsun, biraz bekle" derse (**429 hatası**) bekliyoruz.
- Bir anda 8 kişiyle gidiyoruz (**8 iş parçacığı**, threads).

> **Anahtar:** TMDB, kullanım için ücretsiz bir API anahtarı ister. Anahtar `.env` dosyasında durur ve **asla**
> kayıt mesajlarına ya da git'e yazılmaz.

---

## `tmdb.py`: TMDB istemcisi

```python
23 API = "https://api.themoviedb.org/3"
24 APPEND = "credits,keywords,videos,translations,release_dates,watch/providers"
```
- **Satır 24:** **Tek istekte** ek bilgileri de iste: ekip ve oyuncular, anahtar kelimeler, videolar
  (fragman), çeviriler (Türkçe başlık ve özet), yaş sınırı ve Türkiye'de nerede izlenebileceği. 13 bin film
  için 6 ayrı istek yerine 1 istek: 6 kat hızlı.

```python
36 class TMDB:
39     def __init__(self, key: str, cache_dir: Path = CACHE / "tmdb", max_retries: int = 5):
40         self._key = key
41         self.cache_dir = cache_dir
42         self.max_retries = max_retries
43         self._local = threading.local()
```
- **Satır 36:** Bir **sınıf**: Anahtarı, önbellek klasörünü ve ayarları bir arada tutar.
- **Satır 40:** `_key`: Başındaki `_` "dışarıdan dokunma" anlamında bir uyarı.
- **Satır 43:** Her iş parçacığının kendi bağlantısı olsun (aynı bağlantıyı aynı anda iki iş parçacığı kullanırsa
  karışır).

```python
50     def get(self, path: str, **params) -> dict | None:
51         for attempt in range(self.max_retries):
52             try:
53                 r = self._session().get(f"{API}{path}", params={"api_key": self._key, **params}, timeout=30)
54             except requests.RequestException as e:
55                 log.warning("%s: baglanti hatasi (%s), tekrar %d", path, type(e).__name__, attempt + 1)
56                 time.sleep(2 ** attempt)
57                 continue
```
- **Satır 50:** `**params`: İstediğin kadar adlandırılmış ek girdi (ör. `language="en-US"`).
- **Satır 51:** En fazla 5 deneme.
- **Satır 53:** İsteği gönder. `{"api_key": ..., **params}`: anahtarı ve ek girdileri tek sözlükte birleştir.
- **Satır 54–57:** İnternet koptuysa uyar, bekle, tekrar dene. Bekleme `2 ** attempt` = 1, 2, 4, 8, 16 saniye:
  **üstel geri çekilme** (exponential backoff). Her başarısız denemede biraz daha uzun bekleriz.
  Uyarıda URL değil yalnızca `path` yazılır, çünkü URL anahtarı içerir.

```python
58             if r.status_code == 404:
59                 return None
60             if r.status_code == 401:
61                 raise PermissionError("TMDB anahtari gecersiz (401). .env dosyasini kontrol edin.")
62             if r.status_code == 429:
63                 time.sleep(float(r.headers.get("Retry-After", 2 ** attempt)))
64                 continue
65             if r.status_code >= 500:
66                 time.sleep(2 ** attempt)
67                 continue
68             r.raise_for_status()
69             return r.json()
70         raise RuntimeError(f"{path}: {self.max_retries} denemede yanit alinamadi")
```
- HTTP durum kodları:

| Kod | Anlamı | Ne yapıyoruz |
|---|---|---|
| 200 | Tamam | JSON'u döndür (satır 69) |
| 404 | Böyle bir film yok | `None` döndür |
| 401 | Anahtar geçersiz | Hemen dur, açık bir mesaj ver |
| 429 | Çok hızlı soruyorsun | Sunucunun söylediği kadar (`Retry-After`) bekle |
| 5xx | Sunucu tarafında sorun | Bekle, tekrar dene |

```python
72     def movie(self, tmdb_id: int) -> dict | None:
74         f = self.cache_dir / "movie" / f"{tmdb_id}.json"
75         if f.exists():
76             data = json.loads(f.read_text(encoding="utf-8"))
77             return None if data.get("_not_found") else data
78         data = self.get(f"/movie/{tmdb_id}", language="en-US", append_to_response=APPEND)
79         f.parent.mkdir(parents=True, exist_ok=True)
80         f.write_text(json.dumps(data if data is not None else {"_not_found": True}), encoding="utf-8")
81         return data
```
- **Satır 74–77:** Önbellekte varsa internete gitme. "Bulunamadı" sonucu da önbelleğe yazılır
  (`_not_found`), böylece olmayan film tekrar tekrar sorulmaz.
- **Satır 78–81:** Yoksa API'ye sor, cevabı diske yaz, döndür.

```python
83     def movies(self, ids: list[int], workers: int = 8) -> dict[int, dict | None]:
85         with ThreadPoolExecutor(max_workers=workers) as ex:
86             futs = {ex.submit(self.movie, int(i)): int(i) for i in ids}
87             for n, fut in enumerate(as_completed(futs), 1):
88                 out[futs[fut]] = fut.result()
```
- **Satır 85:** 8 işçilik bir havuz.
- **Satır 86:** Her film için bir iş gönder. `futs` sözlüğü "hangi iş hangi film?" bilgisini tutar.
- **Satır 87–88:** Biten işin sonucunu al. `as_completed`: hangisi önce biterse onu ver.

### Yardımcı fonksiyonlar

- `_tr(translations, field)` (satır 94): Çeviriler listesinde dili `"tr"` olanı bul, istenen alanı döndür
  (Türkçe başlık ya da özet).
- `_trailer(videos)` (satır 102): YouTube'daki fragmanlardan en uygununu seç. Sıralama: önce resmi olanlar,
  sonra Türkçe/İngilizce olanlar, sonra en eski yayınlanan.
- `_certification(...)` (satır 112): Türkiye yaş sınırı.
- `parse_movie(d)` (satır 121): TMDB'nin iç içe JSON yanıtını **düz bir satıra** çevirir (`FIELDS` listesindeki
  30 alan). Örnek: `credits.crew` içinden işi "Director" olanların adları → `directors` sütunu.

```python
143        "writers": list(dict.fromkeys(c["name"] for c in crew if c.get("department") == "Writing"))[:5],
```
- **Satır 143:** `dict.fromkeys(...)`: **sırayı koruyarak** tekrarları silmenin Python hilesi (bir senarist
  birden fazla görevde listelenebilir).

---

## `tmdb_ml.py`: MovieLens filmlerini zenginleştir

```python
26     key = tmdb_key()
27     if not key:
28         log.warning("TMDB_API_KEY yok: zenginlestirme atlandi (bos dosya yazildi).")
29         empty().to_parquet(out, index=False)
31         return 0
```
- **Satır 27–31:** Anahtar yoksa **hata vermez**: boş ama doğru sütunlu bir dosya yazar. Böylece anahtarı olmayan
  biri de pipeline'ın geri kalanını çalıştırabilir (ör. Ahmet sinir ağı için).

```python
33     cat = pd.read_parquet(INTERIM / "catalog_ml.parquet", columns=["tmdb_id"])
34     ids = sorted({int(x) for x in cat["tmdb_id"].dropna()})
36     raw = TMDB(key).movies(ids, workers=params()["tmdb"]["workers"])
37     rows = [parse_movie(d) for d in raw.values() if d]
```
- **Satır 34:** TMDB numarası olan filmler; `{...}` küme olduğu için tekrarlar silinir.
- **Satır 36–37:** Hepsini çek, bulunanları düz satırlara çevir.

Sonuç: 13.156 filmden 13.035'i bulundu. Afiş %99,98, fragman %92, Türkçe özet %73.

## `tmdb_new.py`: 2020–2026 yeni filmleri bul

```python
23 def discover_ids(api: TMDB, start: str, end: str, min_votes: int) -> list[int]:
25     for year in range(int(start[:4]), int(end[:4]) + 1):
26         lo = max(start, f"{year}-01-01")
27         hi = min(end, f"{year}-12-31")
28         page, total = 1, 1
29         while page <= total and page <= 500:
30             res = api.get("/discover/movie", **{
31                 "primary_release_date.gte": lo, "primary_release_date.lte": hi,
32                 "vote_count.gte": min_votes, "sort_by": "vote_count.desc",
33                 "include_adult": "false", "page": page,
34             }) or {}
35             ids += [m["id"] for m in res.get("results", [])]
36             total = res.get("total_pages", 0)
37             page += 1
39     return list(dict.fromkeys(ids))
```
- **Satır 25:** Yıl yıl sorgula (2020, 2021, ..., 2026). TMDB tek sorguda en fazla 500 sayfa verir; yıllara
  bölmek bu sınıra takılmayı önler.
- **Satır 31–33:** Sorgu: bu tarih aralığında çıkmış, **en az 500 oy almış**, yetişkin içerikli olmayan filmler.
  500 oy eşiği kataloğu yönetilebilir ve bilinen filmlerden oluşan bir yapıda tutar.
- **Satır 29, 36–37:** Bütün sayfaları gez. `.gte` = "büyük ya da eşit", `.lte` = "küçük ya da eşit".
- **Satır 39:** Tekrarları sil, sırayı koru.

Sonra MovieLens'te zaten olanlar çıkarılır (satır 54–55) ve kalanların detayı çekilir. Sonuç: **1.357 yeni film**
(18 Kasım 2026 itibarıyla).

## `merge.py`: Tek katalog

```python
22 GENRE_MAP = {"Science Fiction": "Sci-Fi", "Family": "Children", "Music": "Musical", "TV Movie": "Drama"}
```
- **Satır 22:** TMDB ve MovieLens tür adları farklı. Hepsini MovieLens sözlüğüne çevir.

```python
27 def _as_list(x) -> list:
28     if x is None or (isinstance(x, float) and np.isnan(x)):
29         return []
30     return list(x)
```
- **Satır 27–30:** Eksik değer (`None` ya da `NaN`) → boş liste. Parquet'ten gelen numpy dizisi → Python
  listesi. **NaN** (Not a Number) pandas'ın "boş" işaretidir ve bir ondalık sayıdır; bu yüzden
  `isinstance(x, float)` kontrol ediliyor.

```python
45     df = ml.merge(top, on="item", how="left")
50     df = df.merge(t_ml, on="tmdb_id", how="left", suffixes=("", "_tmdb"))
```
- **Satır 45:** MovieLens kataloğuna en güçlü 10 Genome etiketini ekle.
- **Satır 50:** TMDB bilgilerini `tmdb_id` üzerinden ekle. Aynı adlı sütun varsa TMDB'ninkinin sonuna `_tmdb`
  eklenir.

```python
54     tmdb_year = pd.to_numeric(df.get("release_date", pd.Series(dtype=str)).str[:4], errors="coerce").astype("Int64")
56     df["year"] = df["year"].fillna(tmdb_year)
57     no_genre = df["genres"].map(len) == 0
58     df.loc[no_genre, "genres"] = df.loc[no_genre, "genres_tmdb"].map(map_genres)
```
- **Satır 54–56:** Yılı eksik filmlere TMDB'deki çıkış tarihinin yılını yaz (12 film düzeldi).
- **Satır 57–58:** Türü olmayan filmlere TMDB türlerini yaz (30 film düzeldi).

```python
62     n_ml = len(df)
63     new = t_new[~t_new["tmdb_id"].isin(df["tmdb_id"].dropna())].drop_duplicates("tmdb_id").copy()
64     if len(new):
65         new["item"] = np.arange(n_ml, n_ml + len(new), dtype="int32")
66         new["source"] = "tmdb_new"
73         df = pd.concat([df, new], ignore_index=True)
```
- **Satır 65:** Yeni filmlere MovieLens filmlerinin **arkasından** numara ver: 13.172, 13.173, ... Böylece
  MovieLens filmlerinin numaraları (puan tablosundaki `item`) hiç değişmez.
- **Satır 66:** `source` sütunu filmin nereden geldiğini söyler: `"movielens"` ya da `"tmdb_new"`.
- **Satır 73:** Alt alta ekle.

Sonuç `data/processed/films.parquet`: **14.529 film** (13.172 + 1.357).

## Kendini dene

1. Önbellek olmasaydı pipeline'ı ikinci kez çalıştırdığımızda ne olurdu?
2. 429 hatası alınca neden hemen tekrar sormuyoruz?
3. Yeni filmler neden 13.172'den başlayarak numaralanıyor?
4. TMDB anahtarı yokken `tmdb_ml.py` neden hata vermiyor?
5. `dict.fromkeys(liste)` ile `set(liste)` arasındaki fark ne?
