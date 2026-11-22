# 16 · Model paketi ve öneri motoru (`export.py`, `recommend.py`)

## Hedef

- 25 milyon puandan **23 MB'lık** bir model paketinin nasıl üretildiğini görmek
- Web sitesinin kullandığı `Recommender` sınıfını satır satır anlamak
- Önerinin **gerekçesinin** ("çünkü X'i beğendin") nasıl hesaplandığını öğrenmek

## Benzetme: Yemek tarifi kartı

Bir aşçı yıllarca deneme yaparak (25 milyon puan) bir tarif buldu. Lokantaya bütün deneme defterlerini değil,
yalnızca **tarif kartını** verir. Bizim tarif kartımız: her filmin en yakın 50 komşusu (`neighbors.parquet`) ve
film bilgileri (`items.parquet`).

---

## `export.py`: Paketi üret

Değerlendirmeden farkı: **Bütün puanlarla** (fit + val + test) eğitilir. Ölçüm bitti; artık kullanıcıya giden
model eldeki bütün bilgiyi kullanmalı.

```python
39     films = pd.read_parquet(PROCESSED / "films.parquet").sort_values("item").reset_index(drop=True)
40     n_total = len(films)
41     allr = pd.concat([d.fit, d.val, d.test], ignore_index=True)
42     R, T = matrices(allr, d.n_users, n_total)
```
- **Satır 40:** 14.529 film (MovieLens + yeni).
- **Satır 42:** Puan matrisi 14.529 sütunlu kurulur. Yeni filmlerin sütunları **boş** (puan yok).

```python
45     gp = np.load(PROCESSED / "genome_pred.npz")
46     G_all = np.vstack([d.genome, gp["matrix"]])
47     g_items = np.concatenate([d.genome_items, gp["item"]])
48     C = compute_components(R, G_all, g_items)
49     m = ItemKNN(C, k=max(hyb["k"], n_keep), shrink=hyb["shrink"], gamma=hyb["gamma"], tau=hyb["tau"]).fit(R, ts=T)
```
- **Satır 46–47:** Gerçek Genome + tahmini Genome'u alt alta koy. Artık 14.529 filmin hepsinin içerik vektörü var.
- **Satır 48–49:** Hibrit komşu grafiği. Yeni filmlerin komşuları tamamen içerikten gelir (n = 0).

```python
53     for i in range(S.shape[0]):
54         lo, hi = S.indptr[i], S.indptr[i + 1]
57         j, v = S.indices[lo:hi], S.data[lo:hi]
58         order = np.argsort(-v)[:n_keep]
60         n = C.N[i, j]
61         rows.append(pd.DataFrame({
62             "item": np.int32(i), "neighbor": j.astype("int32"), "rank": np.arange(1, len(j) + 1, dtype="int16"),
63             "sim": v.astype("float32"), "sim_cf": C.S_cf[i, j].astype("float32"),
64             "sim_content": ...,
65             "n_common": n.astype("int32"),
66             "w_behavior": (n / (n + hyb["shrink"]) ...).astype("float32"),
```
- **Satır 53–58:** Her film için komşularını (CSR'den) al ve benzerliğe göre sırala.
- **Satır 61–66:** Her komşuluk için bir satır: film, komşu, sıra, hibrit benzerlik, davranış benzerliği, içerik
  benzerliği, **ortak izleyici sayısı** ve **davranış ağırlığı w**. Son ikisi "neden önerildi?" açıklaması için
  saklanır: w ≥ 0,5 ise gerekçe "davranış", değilse "içerik".

Sonuç: 14.529 film × 50 komşu = **726.450 satır** (`neighbors.parquet`, 13 MB).

```python
71     counts = np.asarray((R != 0).sum(axis=0)).ravel()
72     items["n_ratings"] = counts[items["item"]].astype("int64")
76     items["pop_rank"] = pd.Series(list(zip(-items["n_ratings"], -tmdb_votes, strict=True))).rank(
77         method="first").astype("int32").to_numpy()
```
- **Satır 76–77:** Popülerlik sırası: Önce MovieLens puan sayısına, eşitse (yeni filmlerde 0) TMDB oy sayısına
  göre. Eksi işareti = büyükten küçüğe.

---

## `recommend.py`: Öneri motoru

### Yükleme

```python
27     def __init__(self, model_dir: Path = MODELS):
28         self.card = read_json(model_dir / "model_card.json")
29         self.items = pd.read_parquet(model_dir / "items.parquet").set_index("item", drop=False)
30         nb = pd.read_parquet(model_dir / "neighbors.parquet")
31         n = int(self.items["item"].max()) + 1
32         self.nb = nb
33         self.S = sp.csr_matrix((nb["sim"].to_numpy(), (nb["item"].to_numpy(), nb["neighbor"].to_numpy())),
34                                shape=(n, n))
35         self._pair = nb.set_index(["item", "neighbor"])
36         self.global_mean = float(self.card["global_mean"])
37         self.lam = float(self.card.get("user_mean_shrink", 5.0))
```
- **Satır 29:** Film tablosu; `item` hem sütun hem satır etiketi (hızlı erişim: `self.items.loc[5]`).
- **Satır 33–34:** Komşu tablosundan seyrek benzerlik matrisi S kur: S[film, komşu] = benzerlik.
- **Satır 35:** (film, komşu) çiftinden detaylara hızlı erişim (açıklama için).
- **Satır 36–37:** Büzülmüş ortalama için genel ortalama (3,54) ve λ = 5.
- Yükleme ~0,1 saniye sürer.

### Arama

```python
40     def search(self, query: str, limit: int = 10) -> list[int]:
41         q = query.strip().lower()
43         hay = (it["title"].fillna("") + " | " + it["title_tr"].fillna("") + " | " + it["alt_title"].fillna(""))
44         hit = it[hay.str.lower().str.contains(q, regex=False)]
45         return hit.sort_values("pop_rank")["item"].head(limit).tolist()
```
- **Satır 43:** Her film için İngilizce, Türkçe ve alternatif başlıkları tek metinde birleştir ("samanlık").
- **Satır 44:** Sorgu metni içinde geçen filmler. `regex=False`: Sorgudaki özel karakterler desen sayılmasın.
- **Satır 45:** En popülerler önce. "matrix" araması önce The Matrix'i, sonra devam filmlerini bulur.

### Öneri

```python
61     def _centered(self, ratings: dict[int, float]) -> tuple[np.ndarray, np.ndarray]:
62         idx = np.array(list(ratings), dtype=int)
63         val = np.array(list(ratings.values()), dtype=np.float32)
64         mu = (val.sum() + self.lam * self.global_mean) / (len(val) + self.lam)
65         return idx, val - mu
```
- **Satır 62–63:** `{film: puan}` sözlüğünden iki dizi: filmler ve puanlar.
- **Satır 64:** Büzülmüş ortalama (Bölüm 4).
- **Satır 65:** Sapmalar.

```python
67     def recommend(self, ratings, n=10, genres=None, min_year=None, explain=True, only_new=False):
71         if not ratings:
72             return self.popular(n)
73         idx, dev = self._centered(ratings)
74         d = np.zeros(self.S.shape[1], dtype=np.float32)
75         d[idx] = dev
76         score = self.S @ d
77         score[idx] = -np.inf
```
- **Satır 71–72:** Hiç puan yoksa popüler filmleri göster.
- **Satır 74–75:** 14.529 uzunluğunda, yalnızca puanlanan filmlerde sapma olan bir vektör.
- **Satır 76:** **Bütün öneri hesabı tek satır:** skor[i] = Σ_j S[i, j] · sapma[j]. Bölüm 12'deki formülün
  aynısı (yakınlık ağırlığı hariç; sitedeki kullanıcının zaman bilgisi yok).
- **Satır 77:** Puanlanmış filmleri önerme.

```python
78         mask = np.ones_like(score, dtype=bool)
79         if genres:
...
83         if min_year:
...
85         if only_new and "source" in self.items:
86             mask &= (self.items["source"].reindex(range(len(score))) == "tmdb_new").to_numpy()
87         score[~mask] = -np.inf
88         top = np.argsort(-score)[:n]
89         top = top[np.isfinite(score[top]) & (score[top] > 0)]
```
- **Satır 78–87:** İsteğe bağlı filtreler: tür, en erken yıl, yalnızca yeni filmler. `&=` "ve" ile birleştirir.
- **Satır 88:** En yüksek n skor.
- **Satır 89:** Yalnızca pozitif skorlular (beğendiklerine gerçekten benzeyenler).

### Gerekçe: "Çünkü X'i beğendin"

```python
98     def explain(self, item, idx, dev, top=3):
100        row = self.S.getrow(item)
101        sims = dict(zip(row.indices.tolist(), row.data.tolist(), strict=True))
102        contrib = [(j, sims.get(int(j), 0.0) * v) for j, v in zip(idx, dev, strict=True)]
103        contrib = sorted([c for c in contrib if c[1] > 0], key=lambda c: -c[1])[:top]
104        total = sum(c[1] for c in contrib) or 1.0
```
- **Satır 100–101:** Önerilen filmin komşuları ve benzerlikleri: `{komşu: benzerlik}`.
- **Satır 102:** Kullanıcının puanladığı her film için **katkı** = benzerlik × sapma. Skor zaten bu katkıların
  toplamıydı; açıklama, toplamı oluşturan parçaları gösterir.
- **Satır 103:** Pozitif katkıları büyükten küçüğe sırala, ilk 3'ü al.
- **Satır 104:** Pay hesabı için toplam.

```python
107        for j, c in contrib:
108            pr = self._pair.loc[(item, int(j))]
110            kind = "davranis" if pr["w_behavior"] >= 0.5 else "icerik"
111            out.append({"item": int(j), "title": ..., "share": float(c / total),
112                        "kind": kind, "n_common": int(pr["n_common"]), "shared_tags": sorted(tags_i & tags_j)[:5]})
```
- **Satır 110:** w ≥ 0,5 (en az 100 ortak izleyici) ise gerekçe davranış, değilse içerik.
- **Satır 112:** İki filmin ortak Genome etiketleri: küme kesişimi `&`.

### Yeni filmler rafı

```python
120    def new_releases(self, ratings, n=10, pop_weight=None, explain=True):
...
136        content = (self.S @ d)[shelf]
137        z = (content - content.mean()) / (content.std() + 1e-9) ...
138        votes = np.log1p(it["vote_count"].fillna(0).to_numpy(dtype=float))[shelf] ...
140        zp = (votes - votes.mean()) / (votes.std() + 1e-9) ...
141        total = z + beta * zp
```
- **Satır 136:** Yalnızca 1.357 yeni filmin içerik skoru.
- **Satır 137:** z-skoru (Bölüm 4): ortalama 0, yayılım 1.
- **Satır 138:** TMDB oy sayısının logaritması (1 milyon oy, bin oyu ezmesin).
- **Satır 141:** Toplam = z(içerik) + β · z(popülerlik), β = 1. İkisi de z-skoru olduğu için aynı ölçekte toplanabilir.

## Çalıştır

```python
from filmrec.recommend import Recommender
rec = Recommender()
puanlar = {rec.search(ad, 1)[0]: 5.0 for ad in ["Toy Story", "Finding Nemo", "Ratatouille", "Up"]}
for x in rec.recommend(puanlar, n=3):
    print(x["title"], x["year"], "| çünkü", x["because"][0]["title"], x["because"][0]["kind"])
```
Gerçek çıktı:
```
Sevimli Canavarlar 2001 | çünkü Kayıp Balık Nemo davranis
İnanılmaz Aile 2004 | çünkü Kayıp Balık Nemo davranis
VOL-İ 2008 | çünkü Yukarı Bak davranis
```

Komut satırından:
```bash
.venv/bin/python -m filmrec.recommend --like "Toy Story" --like "Up" --yeni
```

## Kendini dene

1. Model paketi neden 25 milyon puan yerine yalnızca komşu listesini içeriyor?
2. `score = self.S @ d` satırı hangi formülü hesaplıyor?
3. Bir önerinin gerekçesi neden bazen "davranış", bazen "içerik"?
4. Yeni filmler rafında içerik skoru ile oy sayısı neden z-skoruna çevrilip toplanıyor?
5. Hiç puanı olmayan kullanıcıya ne gösterilir?
