# 15 · Yeni filmler: metinden etiket tahmini (`genome_text.py`, `genome_predict.py`)

## Hedef

- 2020–2026 filmlerinin hem puanı hem Tag Genome'u olmadığı halde nasıl önerilebildiğini anlamak
- TF-IDF, PCA ve Ridge regresyonunu basitçe öğrenmek
- Tahmin kalitesinin nasıl doğrulandığını görmek

## Sorun

Dune: Bölüm İki (2024) MovieLens'te yok: puan yok. Tag Genome da yok, çünkü Genome yalnızca MovieLens filmleri
için hesaplandı. Ama TMDB'de **metni** var: konu özeti, anahtar kelimeler ("desert", "space opera"), türler,
yönetmen, oyuncular.

## Fikir

Eski filmlerin **hem metni hem Genome'u** var. Eski filmlerden "metin → Genome" ilişkisini **öğrenip** yeni
filmlere uygularız.

Benzetme: Bir öğretmen yüzlerce kompozisyonu okuyup notlamış. Sen bu notlardan "hangi kelimeler yüksek not
getiriyor" diye öğrenirsin; sonra hiç notlanmamış yeni bir kompozisyona tahmini not verirsin.

---

## 1. Metni sayıya çevirmek: TF-IDF

Bilgisayar kelimeyi anlamaz, sayıyı anlar. **TF-IDF** her kelimeye bir önem puanı verir:
- **TF** (terim sıklığı): Kelime bu metinde çok geçiyorsa önemli.
- **IDF** (ters belge sıklığı): Kelime **her** metinde geçiyorsa ("film", "the") önemsiz. Nadir kelimeler ayırt edici.

"space opera" anahtar kelimesi az sayıda filmde geçer → yüksek IDF → güçlü ipucu.

### Kod: `text_features`

```python
27 def _slug(s) -> str:
28     return re.sub(r"[^0-9a-z]+", "", str(s).lower())
```
- **Satır 27–28:** "Christopher Nolan" → "christophernolan". Harf/rakam dışındaki her şeyi sil; böylece bir isim
  tek bir "kelime" olur.

```python
31 def _tokens(prefix: str, xs, limit: int | None = None) -> str:
32     xs = [] if xs is None or (isinstance(xs, float) and np.isnan(xs)) else list(xs)
33     return " ".join(f"{prefix}_{_slug(x)}" for x in xs[:limit] if _slug(x))
```
- **Satır 33:** Bir listeyi ön ekli kelimelere çevir: yönetmenler → `"dir_christophernolan"`, türler →
  `"g_sciencefiction"`. **Ön ek neden var?** "Drama" bir tür de olabilir, bir anahtar kelime de; ön ek ikisini ayırır.

```python
36 def text_features(films, weights=(1.0, 0.8, 0.7)) -> sp.csr_matrix:
41     kw = films["keywords"].map(lambda x: _tokens("kw", x))
42     meta = (films["genres_tmdb"].map(lambda x: _tokens("g", x)) + " "
43             + films["directors"].map(lambda x: _tokens("dir", x)) + " "
44             + films["cast"].map(lambda x: _tokens("cast", x, 5)) + " "
45             + films["original_language"].fillna("").map(lambda x: f"lang_{x}" if x else "") + " "
46             + films["year"].map(lambda y: "" if pd.isna(y) else f"dec_{int(y) // 10 * 10}"))
47     ov = films["overview_en"].fillna("")
```
Her film için üç "belge" hazırlanır:
- **Satır 41:** Anahtar kelimeler.
- **Satır 42–46:** Üst bilgi: türler, yönetmen, ilk 5 oyuncu, orijinal dil, on yıl (`dec_1990`). `// 10 * 10`:
  1994 → 1990.
- **Satır 47:** İngilizce özet (Türkçe özet her filmde yok, İngilizce neredeyse hepsinde var).

```python
48     specs = [(kw, dict(token_pattern=r"\S+", min_df=2, sublinear_tf=True)),
49              (meta, dict(token_pattern=r"\S+", min_df=2, sublinear_tf=True)),
50              (ov, dict(stop_words="english", min_df=3, max_features=30000, sublinear_tf=True))]
51     blocks = []
52     for (docs, kwargs), w in zip(specs, weights, strict=True):
53         if docs.str.strip().ne("").sum() >= 3:
54             blocks.append(w * normalize(TfidfVectorizer(**kwargs).fit_transform(docs)))
55     return normalize(sp.hstack(blocks).tocsr().astype(np.float32))
```
- **Satır 48:** `token_pattern=r"\S+"`: Boşlukla ayrılmış her parça bir kelime (ön ekli kelimeler bozulmasın).
  `min_df=2`: En az 2 filmde geçmeyen kelimeyi at (tek filmlik kelime genelleşemez). `sublinear_tf`: Tekrarı
  log ile yumuşat.
- **Satır 50:** Özette İngilizce dolgu kelimelerini ("the", "and") at, en fazla 30.000 kelime.
- **Satır 54:** Her bloğu ayrı TF-IDF'le, boyunu 1 yap, ağırlıkla çarp: anahtar kelimeler 1,0, üst bilgi 0,8, özet 0,7.
- **Satır 55:** Üç bloğu yan yana ekle (`hstack`) ve tekrar normalize et. Her film artık on binlerce
  boyutlu, çoğu sıfır bir vektör.

## 2. Tahmin yöntemi A: Ridge + PCA

### PCA: 1.128 etiketi 128 sayıya sıkıştır

1.128 etiket birbirinden bağımsız değil: "sci-fi", "scifi", "science fiction" neredeyse aynı şeyi söylüyor.
**PCA** bu tekrarları toplayıp 1.128 sayıyı 128 "özet sayıya" sıkıştırır. Benzetme: 1.128 soruluk kişilik
testini 128 ana kişilik özelliğine indirmek.

### Ridge regresyonu

Metin vektöründen bu 128 özet sayıyı tahmin eden **doğrusal** bir model: "space opera kelimesi var → 7. özet
sayısını 0,3 artır" gibi binlerce kural öğrenir. "Ridge", katsayıları küçük tutarak ezberlemeyi (aşırı uyumu)
önler.

```python
65     def fit(self, X: sp.csr_matrix, G: np.ndarray):
66         self.X_, self.G_ = X.tocsr(), G.astype(np.float32)
67         if self.method in {"ridge", "ensemble"}:
68             n_comp = min(self.pca_components, G.shape[0] - 1, G.shape[1])
69             self.pca_ = PCA(n_comp, random_state=self.seed).fit(self.G_)
70             self.ridge_ = Ridge(alpha=self.ridge_alpha).fit(self.X_, self.pca_.transform(self.G_))
71         return self
```
- **Satır 68:** 128 bileşen (çok küçük test verilerinde daha az).
- **Satır 69:** Genome'u 128 boyuta sıkıştırmayı öğren.
- **Satır 70:** Metin → 128 özet sayı ilişkisini öğren.

```python
73     def _ridge(self, X) -> np.ndarray:
74         z = self.ridge_.predict(X)
75         if z.ndim == 1:
76             z = z[:, None]
77         return self.pca_.inverse_transform(z).clip(0, 1)
```
- **Satır 74:** 128 özet sayıyı tahmin et.
- **Satır 75–76:** Tek bileşen varsa Ridge düz dizi döndürür; iki boyutlu yap (testlerde yakalanan bir hata).
- **Satır 77:** 128 sayıyı tekrar 1.128 etikete aç ve 0–1 aralığına kırp.

## 3. Tahmin yöntemi B: Metin-KNN

"Metni en çok benzeyen 50 eski filmin Genome'larının ortalaması." Aynı KNN fikri, bu kez metin üzerinde!

```python
79     def _knn(self, X, chunk: int = 2048) -> np.ndarray:
81         k = min(self.knn_k, self.X_.shape[0] - 1)
82         for s in range(0, X.shape[0], chunk):
83             S = (X[s:s + chunk] @ self.X_.T).toarray()
84             idx = np.argpartition(-S, k - 1, axis=1)[:, :k]
85             w = np.take_along_axis(S, idx, axis=1).clip(0) ** self.knn_power + 1e-9
86             out[s:s + chunk] = (w[:, :, None] * self.G_[idx]).sum(1) / w.sum(1, keepdims=True)
```
- **Satır 83:** Yeni filmlerin metni ile eski filmlerin metni arasındaki kosinüs (vektörler normalize edildiği
  için nokta çarpım = kosinüs).
- **Satır 84:** En benzer 50 eski film.
- **Satır 85:** Ağırlık = benzerlik² (`knn_power = 2`): Çok benzeyenler çok daha etkili olsun. `+1e-9`: 0'a bölme olmasın.
- **Satır 86:** Ağırlıklı ortalama Genome. `w[:, :, None]`: Ağırlıkları 1.128 etiket boyunca yaymak için bir boyut ekle.

## 4. Topluluk (ensemble)

```python
95         return ((self._ridge(X) + self._knn(X)) / 2).astype(np.float32)
```
İki tahmincinin ortalaması. Farklı hatalar yapan iki tahminci birbirinin hatasını kısmen dengeler.

## 5. Doğrulama: Tahmin ne kadar iyi?

Genome'u **bilinen** eski filmlerin %10'u (1.263 film) gizlenir, tahmin edilir ve gerçekle karşılaştırılır
(`genome_predict.py` satır 40–48).

| Yöntem | Gerçekle kosinüs | Komşu örtüşmesi (ilk 50) |
|---|---|---|
| Ortalama Genome (hiçbir şey öğrenmeden) | 0,00 | %0,4 |
| Metin-KNN | 0,60 | %30 |
| Ridge | 0,63 | %35 |
| **Topluluk** | **0,65** | **%35** |

Yeni film rafında (Bölüm 14): Genome yok 0,008, metin-KNN 0,061, Ridge 0,067, topluluk **0,070**,
gerçek Genome 0,112.

## `genome_predict.py`: Üretim

```python
44     for method in ("ridge", "knn", "ensemble"):
45         m = GenomePredictor(method=method, seed=seed, **kw).fit(X[train_items[~hold]], G_train[~hold])
46         validation[method] = evaluate_prediction(m.predict(X[train_items[hold]]), G_train[hold], G_train[~hold])
```
- **Satır 44–46:** Üç yöntemi gizlenen filmlerde ölç (yukarıdaki tablo).

```python
52     model = GenomePredictor(method=p["method"], seed=seed, **kw).fit(X[train_items], G_train)
53     P = model.predict(X[target]) if len(target) else np.zeros((0, G.shape[1]), np.float32)
```
- **Satır 52:** Seçilen yöntemi **bütün** eski filmlerle eğit.
- **Satır 53:** Genome'u olmayan ama metni olan **1.359 film** için tahmin et (1.357 yeni film + Genome'u
  olmayan 2 eski film).

Örnek tahminler (`reports/genome_predict/stats.json`):

| Film | Tahmin edilen en güçlü etiketler |
|---|---|
| The Batman (2022) | original, vengeance, vigilante, murder, violence, great ending |
| Dune (2021) | original, sci fi, science fiction, scifi, sci-fi, futuristic |
| Spider-Man: No Way Home (2021) | superheroes, action, super hero, pg-13, superhero, original |

Mantıklı! Ama "original" etiketinin hep çıktığına dikkat et: Tahminler ortalamaya doğru kayıyor. Bu yüzden yeni
filmler birbirine fazla benzeyebiliyor (bilinen bir sınırlılık).

## Kendini dene

1. Yeni filmlerin neden Tag Genome'u yok?
2. TF-IDF'te "the" kelimesi neden düşük puan alır?
3. Yönetmen adlarının başına neden `dir_` ekleniyor?
4. PCA neden gerekli? 1.128 etiketi doğrudan tahmin etsek ne olurdu?
5. Doğrulamada neden Genome'u bilinen filmler gizleniyor?
