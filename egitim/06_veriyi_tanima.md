# 06 · Veriyi tanımak (`explore.py`)

## Hedef

- Veriye dokunmadan önce onu **ölçmenin** neden önemli olduğunu anlamak
- "Uzun kuyruk" kavramını öğrenmek
- Film başına 50 puan eşiğinin nasıl seçildiğini görmek

## Benzetme

Bir doktor ilaç yazmadan önce tahlil ister. `explore.py` verinin tahlilidir: kaç kişi var, kaç film var, puanlar
nasıl dağılıyor, eksik ya da bozuk veri var mı? Bu adım veriyi **değiştirmez**, yalnızca ölçer.

## Önemli bulgular (`reports/explore/stats.json`)

| Ölçüm | Değer | Ne anlama geliyor |
|---|---|---|
| Puan | 25.000.095 | |
| Kullanıcı | 162.541 | |
| Puanlanmış film | 59.047 | |
| Tarih | 1995-01-09 → 2019-11-21 | Veri 2019'da bitiyor; 2020 sonrası filmler yok |
| Boşluk oranı | %99,74 | Kullanıcı × film tablosunun neredeyse tamamı boş |
| Ortalama puan | 3,53 | İnsanlar sevdiklerini izleyip puanlıyor |
| 4+ puan oranı | %49,8 | Puanların yarısı "beğendim" |
| Bir kullanıcının puan sayısı (ortanca) | 71 | En az 20 (MovieLens kuralı), en çok 32.202 |
| Bir filmin puan sayısı (ortanca) | **6** | Filmlerin yarısı 6 ya da daha az puan almış! |
| Yinelenen puan / aralık dışı puan | 0 / 0 | Veri temiz |

### Uzun kuyruk

Filmlerin yarısı 6'dan az puan almışken en popüler film (Forrest Gump) 81.491 puan almış. Grafiğe dökünce uzun
bir kuyruk çıkıyor: az sayıda film çok puan almış, çok sayıda film neredeyse hiç puan almamış.
`reports/explore/uzun_kuyruk.png` grafiğine bak.

**Sorun:** 5 kişinin izlediği bir filmle başka bir film arasındaki benzerlik **tesadüftür**. 5 kişiden çıkan
sonuca güvenemeyiz.

### Eşik seçimi tablosu

| Film en az kaç puan almış olmalı? | Kalan film | Kalan puan oranı | Kalanlarda Genome olan |
|---|---|---|---|
| 1 | 59.047 | %100 | %23,4 |
| 10 | 24.330 | %99,6 | %56,8 |
| 20 | 18.430 | %99,2 | %75,0 |
| **50** | **13.176** | **%98,6** | **%99,98** |
| 100 | 10.326 | %97,8 | %100 |
| 500 | 5.386 | %93,1 | %100 |

**50'yi seçtik**, çünkü:
- Puanların %98,6'sı korunuyor (neredeyse hiç bilgi kaybı yok).
- Kalan filmlerin neredeyse tamamının Tag Genome'u var. Bu, hibrit model için şart.
- 100'e çıksak 2.850 film daha kaybederiz, karşılığında pek bir şey kazanmayız.

## Kod satır satır

```python
15 matplotlib.use("Agg")
```
- **Satır 15:** Grafikleri ekranda açmadan dosyaya çiz. "Agg" ekransız çizim motorudur; sunucuda da çalışır.

```python
17 OUT = REPORTS / "explore"
18 ITEM_THRESHOLDS = [1, 10, 20, 50, 100, 200, 500]
```
- **Satır 18:** Denenecek eşikler (yukarıdaki tablonun satırları).

```python
22 def load_ratings():
23     return pd.read_csv(
24         RAW_DIR / "ratings.csv",
25         dtype={"userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"},
26         engine="pyarrow",
27     )
```
- **Satır 25:** Her sütunun türünü önceden söyle. `int32` (4 bayt) varsayılan `int64`'ün (8 bayt) yarısı kadar
  yer tutar; 25 milyon satırda yüzlerce MB tasarruf eder. Zaman damgası 2038'den sonrasına taşabileceği için
  `int64` kalır.
- **Satır 26:** `pyarrow` motoru çok çekirdekli okur; 678 MB'lık dosya saniyeler içinde yüklenir.

```python
30 def _save(fig, name: str) -> None:
31     fig.tight_layout()
32     fig.savefig(OUT / name)
33     plt.close(fig)
```
- **Satır 31–33:** Grafiği sıkıştır, dosyaya kaydet, bellekten sil.

```python
40     r = load_ratings()
41     movies = pd.read_csv(RAW_DIR / "movies.csv")
42     gtags = pd.read_csv(RAW_DIR / "genome-tags.csv")
43     gmovies = pd.read_csv(RAW_DIR / "genome-scores.csv", usecols=["movieId"], engine="pyarrow")["movieId"].unique()
```
- **Satır 43:** Genome dosyasından yalnızca `movieId` sütununu oku, tekrarsız listesini al: "Genome'u olan filmler".

```python
45     years = pd.to_datetime(r["timestamp"], unit="s").dt.year
46     per_item = r.groupby("movieId").size()
47     per_user = r.groupby("userId").size()
48     has_genome = per_item.index.isin(gmovies)
```
- **Satır 45:** Zaman damgasını (1970'ten beri geçen saniye) tarihe çevirip yılını al.
- **Satır 46:** Her film kaç puan almış.
- **Satır 47:** Her kullanıcı kaç puan vermiş.
- **Satır 48:** Her film için "Genome'u var mı?" (True/False).

```python
50     thresholds = []
51     for t in ITEM_THRESHOLDS:
52         keep = per_item >= t
53         thresholds.append({
54             "min_item_ratings": t,
55             "films": int(keep.sum()),
56             "ratings_share": float(per_item[keep].sum() / len(r)),
57             "genome_share_of_kept": float(has_genome[keep.to_numpy()].mean()) if keep.any() else 0.0,
58         })
```
- **Satır 52:** Bu eşiği geçen filmler (True/False listesi).
- **Satır 55:** True'ların toplamı = kaç film kalıyor. (Python'da True = 1, False = 0.)
- **Satır 56:** Kalan filmlerin puanları toplamı ÷ bütün puanlar = korunan oran.
- **Satır 57:** Kalan filmlerin yüzde kaçında Genome var. True/False listesinin ortalaması = True oranı.

```python
60     stats = {
61         "ratings": int(len(r)),
...
67         "sparsity": float(1 - len(r) / (r["userId"].nunique() * r["movieId"].nunique())),
...
70         "per_user_quantiles": {q: float(per_user.quantile(q)) for q in (0.0, 0.25, 0.5, 0.75, 0.9, 0.99, 1.0)},
...
77         "duplicate_ratings": int(r.duplicated(["userId", "movieId"]).sum()),
78         "ratings_out_of_range": int((~r["rating"].between(0.5, 5.0)).sum()),
79     }
80     write_json(OUT / "stats.json", stats)
```
- **Satır 67:** Boşluk oranı = 1 − (dolu hücre ÷ toplam hücre).
- **Satır 70:** **Yüzdelikler** (quantile): 0,5 → ortanca (verinin yarısı bunun altında). `int(...)`/`float(...)`
  numpy sayılarını JSON'a yazılabilir hale getirir.
- **Satır 77:** Aynı kişi aynı filme iki kez puan vermiş mi? (0 çıktı.)
- **Satır 78:** 0,5–5 aralığı dışında puan var mı? `~` = "değil". (0 çıktı.)

```python
90     fig, ax = plt.subplots(figsize=(6, 3.6))
91     gruplar = pd.cut(per_item, bins=[0, 9, 49, 99, 999, per_item.max()],
92                      labels=["1-9", "10-49", "50-99", "100-999", "1000+"])
93     sayim = gruplar.value_counts().sort_index()
94     ax.bar(sayim.index.astype(str), sayim.values / 1000, color="#dd8452")
```
- **Satır 91–92:** `pd.cut`: Her filmi aldığı puan sayısına göre bir kutuya koy ("1-9", "10-49", ...).
- **Satır 93:** Her kutuda kaç film var.
- **Satır 94:** Çubuk grafik çiz (bin film cinsinden).

## Çalıştır

```bash
.venv/bin/python -m filmrec.data.explore
```
Sonra `reports/explore/` klasöründeki PNG dosyalarını VS Code'da aç.

## Kendini dene

1. `explore.py` veriyi neden değiştirmiyor?
2. Bir filmin aldığı puan sayısının ortancası 6 ise bu ne anlama gelir?
3. Eşiği 50 yerine 500 yapsaydık ne kaybederdik?
4. `dtype={"userId": "int32"}` yazmak neden önemli?
