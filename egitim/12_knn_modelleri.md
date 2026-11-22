# 12 · KNN modelleri (`knn.py`)

## Hedef

- Komşu grafiğinden **öneri skorunun** nasıl hesaplandığını anlamak
- Yakınlık ağırlığının (τ) kodda nasıl uygulandığını görmek
- Üç modeli tanımak: Popülerlik (rakip), Item-KNN (bizimki), User-KNN (karşılaştırma)

## Ortak arayüz

Bütün modeller aynı iki fonksiyona sahip. Böylece ölçüm kodu (Bölüm 13) hangi modelle çalıştığını bilmek zorunda
kalmaz:

```python
model.fit(R)                    # R: kullanıcı × film puan matrisi → öğren
model.score(R_satirlari, ...)   # → her kullanıcı için her filmin skoru (yüksek = önce öner)
```

---

## 1. Popülerlik: Yenmemiz gereken rakip

```python
32 class Popularity:
34     name = "Populerlik"
36     def fit(self, R: sp.csr_matrix):
38         self.count_ = np.asarray((R != 0).sum(axis=0)).ravel().astype(np.float32)
39         return self
41     def score(self, R_rows: sp.csr_matrix, self_idx=None) -> np.ndarray:
43         return np.tile(self.count_, (R_rows.shape[0], 1))
```
- **Satır 38:** Her film kaç kişi tarafından puanlanmış (`R != 0` dolu hücreler, `sum(axis=0)` sütun toplamı).
  Sondaki `_` "fit sırasında öğrenilen" demek (scikit-learn geleneği).
- **Satır 39:** `return self`: `Popularity().fit(R)` diye zincirleme yazabilmek için.
- **Satır 43:** Herkese **aynı** skor listesi. `np.tile`: Satırı kullanıcı sayısı kadar alt alta kopyala.

Benzetme: Herkese "en çok satan 10 kitap" listesini veren kitapçı. Basit, ama yenmesi şaşırtıcı derecede zor.

## 2. Item-KNN: Bizim modelimiz

### Skor formülü

```
skor(u, i) = Σ_j  s_ij · (r_uj − μ_u) · exp(−yaş_uj / τ)
```
- j: i'nin komşuları arasından u'nun puanladıkları
- s_ij: i ile j'nin benzerliği (komşu grafiğinden)
- r_uj − μ_u: u, j'yi ortalamasından ne kadar fazla ya da az sevmiş
- exp(−yaş/τ): eski puanların etkisi azalır

### Elle deneyelim

Oyuncak verideki komşu grafiği (k = 2, Bölüm 11). Yeni bir kullanıcı: **Oyuncak Hikayesi = 5, Cinnet = 1.**

1. Ortalaması: Bu kullanıcının kendi genel ortalaması 3; büzülmüş ortalama (5 + 1 + 5×3)/(2 + 5) = **3**.
2. Sapmalar: Oyuncak Hikayesi +2, Cinnet −2.
3. Skorlar:
   - Nemo: komşusu Oyuncak Hikayesi (0,27) → 0,27 × 2 = **0,545**
   - Yukarı Bak: komşusu Oyuncak Hikayesi (0,79) → 0,79 × 2 = **1,576**
   - Yaratık: komşusu Cinnet (0,31) → 0,31 × (−2) = **−0,628** (sevmediğin filme benziyor → aşağı!)

Gerçek çıktı:
```
mu_u [3.]
sapma [[ 2.  0.  0.  0. -2.]]
skor [[ 0.     0.545  1.576 -0.628  0.   ]]
```
Öneri sırası: **Yukarı Bak, Kayıp Balık Nemo.** Yaratık en sonda. (Puanlanmış filmler önerilmez; Bölüm 13'te.)

### Neden paydada bölme yok?

Ders kitaplarında puan **tahmini** için şu formül geçer:
```
tahmin = Σ s_ij · r_uj  /  Σ |s_ij|
```
Biz sıralama yapıyoruz, puan tahmin etmiyoruz. Paydaya bölmek, tek bir zayıf komşusu olan **nadir filmleri**
yukarı taşır: 1 komşu × 5 puan ÷ 1 = 5, yani "kesin beğenir". İlk denemelerde bu, sıralamayı yaklaşık yarıya
düşürdü. Paydasız formül, **birden çok** beğenilen filmle bağlantısı olan filmleri ödüllendirir.

### Kod satır satır

```python
50     def __init__(self, components: Components, k: int = 100, shrink: float = 100.0, gamma: float = 0.0,
51                  tau: float | None = None, content_only: bool = False, name: str | None = None,
52                  gamma_cold: float | None = None):
55         self.c, self.k, self.shrink, self.gamma, self.tau = components, k, shrink, gamma, tau
57         kind = "Icerik-KNN" if content_only else ("Hibrit-KNN" if gamma > 0 else "Item-KNN")
```
- **Satır 50–52:** Ayarlar: bileşenler (Bölüm 11), k komşu, λ büzülme, γ içerik ağırlığı, τ yakınlık.
- **Satır 57:** Ayarlara göre modelin adı: γ = 0 klasik, γ > 0 hibrit, `content_only` yalnızca içerik.

```python
60     def fit(self, R: sp.csr_matrix, ts: sp.csr_matrix | None = None):
66         self.S_ = neighbor_graph(self.c, self.k, self.shrink, self.gamma, content_only=self.content_only,
67                                  gamma_cold=self.gamma_cold)
```
- **Satır 66–67:** Asıl öğrenme: komşu grafiğini kur (Bölüm 11). Eskiden burada puan tahmini (RMSE) için film
  ortalamaları da hesaplanıyordu; proje sıralama yaptığı için `predict` ve RMSE kaldırıldı.

```python
71         self.age_ = None
72         if ts is not None:
73             ts = ts.tocsr().astype(np.float64)
75             dolu = np.diff(ts.indptr) > 0
76             son = np.zeros(ts.shape[0])
77             if ts.nnz:
78                 son[dolu] = np.maximum.reduceat(ts.data, ts.indptr[:-1][dolu])
80             yas = ts.copy()
81             yas.data = ((np.repeat(son, np.diff(ts.indptr)) - ts.data) / 86400.0).astype(np.float32)
82             self.age_ = yas
```
Puanların **yaşını** hesapla. "Yaş" = kullanıcının **son** puanından kaç gün önce verildiği (bugünden değil!
Veri 2019'da bitiyor; bugüne göre hepsi çok eski olurdu).
- **Satır 73:** Zaman damgası matrisi (puan matrisiyle aynı yapıda; hücrelerde saniye var).
- **Satır 75:** Puanı olan kullanıcılar (dolu satırlar).
- **Satır 78:** `np.maximum.reduceat`: Her satırın kendi diliminde en büyük değeri (en yeni puan zamanı) bul.
  Boş satırlar bu fonksiyonu bozduğu için yalnızca dolu satırlara uygulanır.
- **Satır 81:** yaş = (son puan zamanı − bu puanın zamanı) / 86.400 (bir gündeki saniye sayısı) = gün.

```python
85     def score(self, R_rows: sp.csr_matrix, self_idx=None) -> np.ndarray:
92         R_rows = R_rows.tocsr()
95         sapma = center_rows(R_rows, user_means(R_rows))
98         if self.age_ is not None and self.tau and self_idx is not None:
99             agirlik = self.age_[np.asarray(self_idx)].tocsr()
100            agirlik.data = np.exp(-agirlik.data / self.tau).astype(np.float32)
101            sapma = sapma.multiply(agirlik).tocsr()
106        return (sapma @ self.S_.T).toarray()
```
- **Satır 95:** Kullanıcıların puanlarından büzülmüş ortalamalarını çıkar → sapma matrisi (oyun **yönü**).
- **Satır 98:** Yaş bilgisi varsa, τ tanımlıysa ve bu kullanıcılar eğitimde varsa (`self_idx`) yakınlık
  ağırlığını uygula. (Siteye yeni gelen bir kullanıcının zaman bilgisi yok.)
- **Satır 99–100:** Bu kullanıcıların yaş matrisi → `exp(−yaş/τ)` ağırlıkları.
- **Satır 101:** Sapmaları ağırlıkla hücre hücre çarp (`multiply` = eleman eleman çarpım; `@` değil!).
- **Satır 106:** **Formülün tamamı tek satırda:** sapma · Sᵀ. Kullanıcı u ve film i için:
  (sapma · Sᵀ)[u, i] = Σ_j sapma[u, j] · S[i, j] = Σ_j (sapma_uj) · s_ij. Yani bütün kullanıcıların bütün
  filmlerdeki skorları tek bir matris çarpımıyla hesaplanır.

## 3. User-KNN: Karşılaştırma için

Fikir: "Sana en çok benzeyen **kişileri** bul, onların sevdiklerini öner."

Sorun: 162 bin kullanıcının her biriyle benzerlik hesaplamak çok pahalı. Çözüm: rastgele 30.000 kişilik bir
**havuzdan** komşu seç.

```python
122    def fit(self, R: sp.csr_matrix):
124        rng = np.random.default_rng(self.seed)
125        self.pool_idx_ = np.sort(rng.choice(R.shape[0], size=min(self.pool, R.shape[0]), replace=False))
126        P = R[self.pool_idx_]
127        self.Dp_ = center_rows(P, user_means(P))
128        self.Pn_ = normalize(self.Dp_, axis=1).astype(np.float32).tocsr()
```
- **Satır 125:** 30.000 kişilik rastgele havuz (sabit tohum).
- **Satır 127–128:** Havuzdakilerin sapma matrisi ve boyu 1'e getirilmiş hali (kosinüs için).

```python
134    def score(self, R_rows, self_idx=None):
140            Xn = normalize(center_rows(Rb, user_means(Rb)), axis=1).astype(np.float32)
141            S = (Xn @ self.Pn_.T).toarray()
142            if self.shrink > 0:
...
146                S *= co / (co + self.shrink)
147            if self_idx is not None:
...
151                S[np.arange(e - s)[hit], pos[hit]] = -np.inf
152            k = min(self.k, S.shape[1] - 1)
153            idx = np.argpartition(-S, k - 1, axis=1)[:, :k]
154            val = np.take_along_axis(S, idx, axis=1)
155            val[val < 0] = 0.0
156            W = sp.csr_matrix(...)
158            out[s:e] = (W @ self.Dp_).toarray()
```
- **Satır 140–141:** Değerlendirilen kullanıcılarla havuz arasındaki kosinüs benzerliği.
- **Satır 142–146:** Aynı büzülme fikri: Ortak film sayısı azsa benzerliği küçült.
- **Satır 147–151:** Kullanıcı havuzdaysa **kendisiyle** eşleşmesin (kendi puanlarını "tavsiye" olarak almasın).
- **Satır 152–155:** En benzer k = 100 kişi; negatif benzerlikler 0.
- **Satır 158:** Skor = komşuların sapmalarının benzerlikle ağırlıklı toplamı.

### Neden User-KNN değil de Item-KNN?

Test sonucu: User-KNN 0,126, Item-KNN 0,124. **Fark istatistiksel olarak anlamlı değil.** Ama Item-KNN:

| | Item-KNN | User-KNN |
|---|---|---|
| Önerilerde katalog kapsaması | %17,8 | %5,4 |
| Önceden hesaplanıp siteye verilebilir mi? | Evet (film komşuları sabit) | Hayır (her yeni kullanıcı için 30 bin kişiyle karşılaştırma) |
| Açıklama | "X filmini beğendiğin için" | "Sana benzeyen anonim kişiler beğendi" |

## Kendini dene

1. Popülerlik modeli herkese aynı listeyi veriyorsa neden "taban çizgisi" olarak işe yarar?
2. Oyuncak örnekte kullanıcı Cinnet'e 1 yerine 2 verseydi ortalaması, sapmaları ve Yaratık'ın skoru ne olurdu?
3. Yaş neden "bugünden" değil de "kullanıcının son puanından" hesaplanıyor?
4. `D @ self.S_.T` satırı hangi formülü hesaplıyor?
5. Puan tahmini formülündeki paydanın sıralamada neden zararlı olduğunu kendi cümlelerinle anlat.
