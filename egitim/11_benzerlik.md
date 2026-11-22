# 11 · Benzerlik: projenin kalbi (`similarity.py`)

## Hedef

- Film-film benzerliğinin matris çarpımıyla nasıl hesaplandığını görmek
- Ham kosinüs ile adjusted kosinüs arasındaki farkı oyuncak veride görmek
- Projenin kendi fikrini, **"içeriğe doğru büzülme"**yi anlamak
- `similarity.py` dosyasının her fonksiyonunu satır satır okumak

---

## 1. Oyuncak veriyle ham kosinüs

Bölüm 1'deki tablo (boş = 0):

```
      Oyuncak Hikayesi  Kayip Balik Nemo  Yukari Bak  Yaratik  Cinnet
Ayse                 5                 5           4        0       1
Ali                  4                 5           5        1       0
Can                  1                 0           2        5       5
Ece                  0                 1           0        4       5
```

Her filmin vektörü bir **sütundur**. Bütün film çiftlerinin kosinüsü (gerçek çıktı):

```
                  Oyuncak Hikayesi  Kayip Balik Nemo  Yukari Bak  Yaratik  Cinnet
Oyuncak Hikayesi              1.00              0.97        0.97     0.21    0.22
Kayip Balik Nemo              0.97              1.00        0.94     0.19    0.20
Yukari Bak                    0.97              0.94        1.00     0.35    0.29
Yaratik                       0.21              0.19        0.35     1.00    0.97
Cinnet                        0.22              0.20        0.29     0.97    1.00
```

Animasyonlar birbirine, korkular birbirine benziyor. Ama dikkat: Oyuncak Hikayesi ile Cinnet bile **0,22**
çıkıyor; oysa Ayşe birine 5, ötekine 1 vermişti! Bunun nedeni şu: ham puanlar hep pozitif (1–5), yani bütün
vektörler aynı "çeyrekte" duruyor. "1 puan = sevmedim" bilgisi kayboluyor.

## 2. Adjusted kosinüs: önce ortalamayı çıkar

Her kullanıcının puanlarından kendi (büzülmüş) ortalamasını çıkarıyoruz. Gerçek çıktı:

```
genel ort 3.533   kullanici ort (buzulmus) [3.63  3.63  3.407 3.458]
      Oyuncak Hikayesi  Kayip Balik Nemo  Yukari Bak  Yaratik  Cinnet
Ayse              1.37              1.37        0.37     0.00   -2.63
Ali               0.37              1.37        1.37    -2.63    0.00
Can              -2.41              0.00       -1.41     1.59    1.59
Ece               0.00             -2.46        0.00     0.54    1.54
```

Artık Ayşe'nin Cinnet'e verdiği 1, **−2,63** oldu: "sevmedim". Boş hücreler 0 kalıyor (puanlanmamış film
"nötr"dür, "sevmedim" değil).

Yeni benzerlikler:

```
                  Oyuncak Hikayesi  Kayip Balik Nemo  Yukari Bak  Yaratik  Cinnet
Oyuncak Hikayesi              1.00              0.27        0.79    -0.55   -0.77
Kayip Balik Nemo              0.27              1.00        0.38    -0.51   -0.69
Yukari Bak                    0.79              0.38        1.00    -0.94   -0.47
Yaratik                      -0.55             -0.51       -0.94     1.00    0.31
Cinnet                       -0.77             -0.69       -0.47     0.31    1.00
```

Oyuncak Hikayesi ile Cinnet artık **−0,77**: zıt zevkler. Bu çok daha doğru bir tablo. (Oyuncak Hikayesi–Nemo
0,27'ye düştü, çünkü Ece Nemo'ya 1 verip Oyuncak Hikayesi'ni izlememiş. 4 kişilik veride her kişi çok etkili;
gerçek veride binlerce kişi olduğu için bu dalgalanmalar ortalanır.)

Gerçek veride adjusted kosinüs, doğrulamada ham kosinüsten daha iyi sonuç verdi (`docs/MODEL_KARTI.md`).

## 3. Neden matris çarpımı?

Bütün film çiftlerinin nokta çarpımını tek tek döngüyle hesaplamak: 13.172 × 13.172 = **173 milyon çift**.
Python döngüsüyle günler sürer. Bunun yerine:

1. Her film vektörünü uzunluğuna böl (normalize et, boyu 1 olsun).
2. Film × kullanıcı matrisi X ise, **X · Xᵀ** bütün çiftlerin kosinüsünü tek seferde verir.

Çünkü boyu 1 olan iki vektörün nokta çarpımı = kosinüs. Matris çarpımı da zaten "her satırın her satırla nokta
çarpımı"dır. Seyrek matris çarpımı optimize edilmiş C koduyla çalıştığı için dakikalar sürer.

## 4. Ortak izleyici sayısı N

İki filmi **birlikte** puanlayan kişi sayısı. Aynı hileyle: Her dolu hücreye 1 yaz (B matrisi), B · Bᵀ
her çift için ortak kişi sayısını verir. Oyuncak veride (gerçek çıktı):

```
                  Oyuncak Hikayesi  Kayip Balik Nemo  Yukari Bak  Yaratik  Cinnet
Oyuncak Hikayesi                 3                 2           3        2       2
Kayip Balik Nemo                 2                 3           2        2       2
...
```
Köşegen (bir filmin kendisiyle) = filmi puanlayan kişi sayısı.

## 5. Projenin fikri: içeriğe doğru büzülme

Gerçek veride bazı film çiftlerini yalnızca 3 kişi birlikte puanlamıştır. 3 kişiden çıkan benzerlik tesadüftür.

**Klasik çözüm** (büzülme): Benzerliği az kanıtta **sıfıra** çek.
```
s = w · S_davranış        w = n / (n + λ)
```

**Bizim çözümümüz:** Az kanıtta sıfıra değil, **içerik benzerliğine** (Tag Genome) çek:
```
s = w · S_davranış + (1 − w) · γ · S_içerik
```

| Ortak izleyici n | w (λ = 100) | Benzerliğin kaynağı |
|---|---|---|
| 10.000 | 0,99 | Neredeyse tamamen davranış |
| 100 | 0,5 | Yarı yarıya |
| 3 | 0,03 | Neredeyse tamamen içerik |
| **0 (yeni film)** | **0** | **Tamamen içerik** |

Benzetme: Bir arkadaşının film zevkini tanıyorsan onun tavsiyesine güvenirsin (davranış). Tanımıyorsan filmin
konusuna, türüne bakarsın (içerik). Ne kadar iyi tanıdığına göre ikisini karıştırırsın.

**γ (gama)** içerik benzerliğine ne kadar güveneceğimizi ayarlar. γ = 0 klasik KNN'dir. Projede γ = 0,25.

### Ölçek sorunu

Genome benzerlikleri, davranış benzerliklerinden yaklaşık **7 kat büyük** çıkıyor (en iyi 100 komşu için tipik
S_davranış ≈ 0,08, S_içerik ≈ 0,54). Ölçeklemeden toplarsak içerik her şeyi ezer. Bu yüzden S_içerik,
**tipik S_davranış ÷ tipik S_içerik ≈ 0,14** oranıyla küçültülür. Böylece γ = 1 "ikisi aynı ölçekte" demek olur.

---

## Kod satır satır

```python
32  @dataclass
33  class Components:
38      S_cf: np.ndarray
39      N: np.ndarray
40      S_g: np.ndarray | None
41      has_genome: np.ndarray
42      scale: float = 1.0
```
- **Satır 32–42:** Üç büyük matrisi bir arada tutan kutu. Bunlar **bir kez** hesaplanır; 72 farklı ayar bu üç
  matristen türetilir (her ayar için baştan hesaplamaya gerek kalmaz).
  - `S_cf`: davranış benzerliği ("cf" = collaborative filtering, işbirlikçi filtreleme)
  - `N`: ortak izleyici sayısı
  - `S_g`: içerik (Genome) benzerliği
  - 13.172 × 13.172 float32 matrisin her biri ~694 MB yer tutar.

```python
44      @property
45      def unrated(self) -> np.ndarray:
47          return np.diag(self.N) == 0
```
- **Satır 44–47:** `@property`: Fonksiyonu bir özellik gibi kullan (`c.unrated`, parantezsiz). `np.diag(N)`
  köşegeni alır (her filmi kaç kişi puanlamış); 0 ise "hiç puanı olmayan film".

### `typical_top_similarity`: Ölçek oranı için "tipik benzerlik"

```python
50  def typical_top_similarity(S: np.ndarray, k: int = 100, chunk: int = 2048) -> float:
58      n = S.shape[0]
59      k = min(k, n - 1)
60      film_ortalamalari = []
61      for bas in range(0, n, chunk):
62          parca = S[bas:bas + chunk].copy()
64          parca[np.arange(parca.shape[0]), np.arange(bas, bas + parca.shape[0])] = -np.inf
66          en_iyi = -np.partition(-parca, k - 1, axis=1)[:, :k]
67          pozitif = np.where(en_iyi > 0, en_iyi, 0.0)
68          adet = (en_iyi > 0).sum(axis=1)
70          film_ortalamalari.append(np.divide(pozitif.sum(axis=1), adet, out=np.full(len(adet), np.nan),
71                                             where=adet > 0))
72      v = np.concatenate(film_ortalamalari)
73      v = v[np.isfinite(v)]
74      return float(np.median(v)) if len(v) else 0.0
```
- **Satır 59:** Film sayısı k'den azsa k'yi küçült (küçük test verisinde hata vermesin).
- **Satır 61:** 2048 satırlık parçalarla ilerle (bellek taşmasın).
- **Satır 64:** Her filmin kendisiyle benzerliğini −∞ yap; kendisi komşusu sayılmasın.
- **Satır 66:** Her satırın en büyük k değeri. `np.partition`, `argsort`'tan hızlıdır; sıralamaz, yalnızca en
  büyük k'yı öne toplar.
- **Satır 67–71:** Yalnızca **pozitif** benzerliklerin ortalaması. (Negatifler ortalamayı sıfıra çekip oranı
  patlatabilirdi; bu hata testlerde yakalandı ve düzeltildi.) `np.divide(..., where=adet > 0)`: 0'a bölme
  yapma, oralara NaN yaz.
- **Satır 73–74:** NaN'ları at, **ortanca**yı döndür (ortalama yerine ortanca, uç değerlerden etkilenmez).

### `user_means`: Büzülmüş kullanıcı ortalaması

```python
77  def user_means(puanlar, lam=5.0):
87      puanlar = puanlar.tocsr()
88      genel_ortalama = float(puanlar.data.mean()) if puanlar.nnz else 3.5
89      toplam = np.asarray(puanlar.sum(axis=1)).ravel()
90      adet = np.diff(puanlar.indptr)
91      return ((toplam + lam * genel_ortalama) / (adet + lam)).astype(np.float32)
```
- **Satır 88:** Genel ortalama (bütün dolu hücrelerin ortalaması; `.data` yalnızca dolu hücreleri tutar). Hiç puan
  yoksa 3,5 kabul et.
- **Satır 89:** Her satırın (kullanıcının) puan toplamı. `.ravel()` matrisi düz diziye çevirir.
- **Satır 90:** Her kullanıcının puan sayısı. CSR hilesi: `indptr` farkları (Bölüm 3).
- **Satır 91:** μ = (toplam + 5·g) / (adet + 5). Kullanıcının puanlarına 5 tane hayali "genel ortalama" puanı
  eklemek gibi. Oyuncak veride Ayşe: (5+5+4+1 + 5×3,533) / (4+5) = 3,63 ✓

### `center_rows`: Ortalamayı çıkar

```python
94  def center_rows(puanlar, ortalamalar):
103     merkezli = puanlar.tocsr().astype(np.float32, copy=True)
106     merkezli.data -= np.repeat(ortalamalar, np.diff(merkezli.indptr))
107     return merkezli
```
- **Satır 103:** Kopyasını al (orijinal bozulmasın).
- **Satır 106:** **Yalnızca dolu hücrelerden** ortalamayı çıkar. `np.repeat(ortalamalar, adetler)`: Her kullanıcının
  ortalamasını, o kullanıcının puan sayısı kadar tekrarla. Böylece `merkezli.data` ile aynı uzunlukta olur.
  Boş hücreler boş kalır (0 = nötr).

### `_gram_dense`: Bütün çiftlerin nokta çarpımı

```python
110 def _gram_dense(satirlar, chunk):
118     n = satirlar.shape[0]
119     devrik = satirlar.T.tocsr()
120     sonuc = np.empty((n, n), dtype=np.float32)
121     for bas in range(0, n, chunk):
122         sonuc[bas:bas + chunk] = (satirlar[bas:bas + chunk] @ devrik).toarray()
123     return sonuc
```
- **Satır 119:** Devriği al.
- **Satır 121–122:** X · Xᵀ çarpımını 1024 satırlık parçalarla yap ve sonuç matrisine yaz. ("Gram matrisi" =
  bütün çiftlerin nokta çarpımı tablosu.) Satırlar boyu 1 olacak şekilde normalize edildiyse nokta çarpımı =
  kosinüs; böylece tek çarpım 87 milyon çiftin benzerliğini birden verir.

### `genome_similarity`: İçerik benzerliği

```python
126 def genome_similarity(G: np.ndarray) -> np.ndarray:
133     merkezli = G - G.mean(axis=0, keepdims=True)
135     birim = merkezli / np.maximum(np.linalg.norm(merkezli, axis=1, keepdims=True), 1e-9)
136     return (birim @ birim.T).astype(np.float32)
```
- **Satır 133:** Her etiketin bütün filmlerdeki ortalamasını çıkar. **Neden?** "original" gibi bazı etiketler her
  filmde yüksek. Çıkarmazsak her film birbirine benzer görünür ("film olma" sinyali). Adjusted kosinüsün
  içerik versiyonu.
- **Satır 135:** Her satırı boyuna böl. `np.maximum(..., 1e-9)`: Sıfıra bölmeyi önle.
- **Satır 136:** Kosinüs matrisi.

### `compute_components`: Üç matrisi hesapla

```python
139 def compute_components(R, genome, genome_items, chunk=1024):
146     n_film = R.shape[1]
150     merkezli = center_rows(R, user_means(R))
152     film_kullanici = merkezli.T.tocsr()
156     S_cf = _gram_dense(normalize(film_kullanici, axis=1).astype(np.float32).tocsr(), chunk)
```
- **Satır 150:** Önce her puandan kullanıcının ortalamasını çıkar (adjusted kosinüs). Projede yalnızca adjusted
  kosinüs var; ham kosinüs denendi, %12 daha kötü çıktı ve seçenek olarak kaldırıldı.
- **Satır 152:** Devrik: artık satırlar film, sütunlar kullanıcı. Her film = 162 bin sayılık bir vektör.
- **Satır 156:** `normalize(..., axis=1)`: Her film vektörünün boyu 1 olsun. Sonra X·Xᵀ = **kosinüs matrisi**.

```python
161     izledi_mi = film_kullanici.copy()
162     izledi_mi.data[:] = 1.0
164     N = _gram_dense(izledi_mi.astype(np.float32).tocsr(), chunk)
```
- **Satır 161–164:** Bütün dolu hücreleri 1 yap ("izledi mi?"); B·Bᵀ = ortak izleyici sayısı.

```python
167     genome_var = np.zeros(n_film, dtype=bool)
168     S_g = None
169     if genome is not None:
172         genome_tum = np.zeros((n_film, genome.shape[1]), dtype=np.float32)
173         genome_tum[genome_items] = genome
174         genome_var[genome_items] = True
177         S_g = genome_similarity(genome_tum)
178         S_g[~genome_var] = 0.0
179         S_g[:, ~genome_var] = 0.0
```
- **Satır 172–174:** Genome matrisini bütün filmleri kapsayan bir matrise yerleştir (Genome'u olmayan filmler
  sıfır satır kalır).
- **Satır 178–179:** Genome'u olmayan filmlerin içerik benzerliği 0 (bilgi yoksa benzerlik de yok).

```python
182         tipik_cf, tipik_g = typical_top_similarity(S_cf), typical_top_similarity(S_g)
183         if tipik_cf > 0 and tipik_g > 0:
184             scale = tipik_cf / tipik_g
185         else:
187             scale = 1.0
188         S_g *= scale
```
- **Satır 182–188:** Ölçek oranını hesapla ve içerik benzerliğini küçült. Gerçek veride ≈ 0,141. Hesaplanamazsa
  (çok küçük test verisi) 1 kullan.

### `blend_rows`: Hibrit formül

```python
194 def blend_rows(c: Components, rows: slice, shrink: float, gamma: float,
209     ortak = c.N[rows]
211     guven = ortak / (ortak + shrink) if shrink > 0 else (ortak > 0).astype(np.float32)
212     davranis = guven * c.S_cf[rows]
213     if c.S_g is None:
214         return davranis
215     if gamma_cold is None or unrated is None or not unrated.any():
217         return davranis + (1.0 - guven) * gamma * c.S_g[rows] if gamma > 0 else davranis
```
- **Satır 209:** Bu satır parçasının ortak izleyici sayıları (n).
- **Satır 211:** Güven w = n / (n + λ). λ = 0 ise: ortak izleyici varsa w = 1, yoksa 0.
- **Satır 212:** Davranış kısmı: w · S_cf.
- **Satır 217:** **Formülün kendisi:** `w · S_cf + (1 − w) · γ · S_g`. Bütün matris parçasına aynı anda.
- **Satır 219–222:** `gamma_cold`: Yalnızca bir deney için (yeni filmlere ayrı bir γ). Varsayılan kullanımda
  devreye girmez.

### `neighbor_graph`: Her filmin en yakın k komşusu

```python
225 def neighbor_graph(c: Components, k: int, shrink: float, gamma: float, chunk: int = 1024,
235     n = c.N.shape[0]
236     k = min(k, n - 1)
237     unrated = c.unrated if gamma_cold is not None else None
239     for bas in range(0, n, chunk):
240         son = min(bas + chunk, n)
242         if content_only:
243             benzerlik = c.S_g[bas:son].copy() if c.S_g is not None else np.zeros((son - bas, n), np.float32)
245             benzerlik = blend_rows(c, slice(bas, son), shrink, gamma, gamma_cold, unrated)
247         benzerlik[np.arange(son - bas), np.arange(bas, son)] = -np.inf
249         komsu = np.argpartition(-benzerlik, k - 1, axis=1)[:, :k]
250         deger = np.take_along_axis(benzerlik, komsu, axis=1)
252         pozitif = deger > 0
253         satirlar.append(np.repeat(np.arange(bas, son), k).reshape(-1, k)[pozitif])
254         sutunlar.append(komsu[pozitif])
255         degerler.append(deger[pozitif])
257     return sp.csr_matrix((np.concatenate(degerler), (np.concatenate(satirlar), np.concatenate(sutunlar))),
```
- **Satır 242–245:** Hibrit benzerliği hesapla (ya da yalnızca içerik).
- **Satır 247:** Film kendi komşusu olmasın.
- **Satır 249:** Her satırın en büyük k değerinin **konumu** (sırasız).
- **Satır 250:** O konumlardaki değerler.
- **Satır 252:** **Yalnızca pozitif** benzerlikleri tut. Negatif benzerlik "zıt zevk" demektir; komşu sayılmaz.
- **Satır 253–255:** (satır, sütun, değer) üçlülerini topla.
- **Satır 257:** Seyrek matris kur. 13.172 × 50 = 658 bin dolu hücre; yoğun matrisin 173 milyon hücresi yerine.

Oyuncak veride k = 2, λ = 0 (gerçek çıktı):
```
                  Oyuncak Hikayesi  Kayip Balik Nemo  Yukari Bak  Yaratik  Cinnet
Oyuncak Hikayesi              0.00              0.27        0.79     0.00    0.00
Kayip Balik Nemo              0.27              0.00        0.38     0.00    0.00
Yukari Bak                    0.79              0.38        0.00     0.00    0.00
Yaratik                       0.00              0.00        0.00     0.00    0.31
Cinnet                        0.00              0.00        0.00     0.31    0.00
```
Yaratık'ın tek pozitif komşusu Cinnet; ikinci komşu negatif olduğu için atıldı.

## Kendi bilgisayarında dene

```python
import numpy as np, scipy.sparse as sp
from filmrec.models.similarity import compute_components, neighbor_graph
R = sp.csr_matrix(np.array([[5,5,4,0,1],[4,5,5,1,0],[1,0,2,5,5],[0,1,0,4,5]], dtype=float))
C = compute_components(R, None, None)
print(C.S_cf.round(2))
print(neighbor_graph(C, k=2, shrink=0, gamma=0).toarray().round(2))
```

## Kendini dene

1. Ham kosinüste Oyuncak Hikayesi–Cinnet neden pozitif (0,22) çıktı?
2. Ortalama çıkarılırken neden boş hücrelere dokunulmuyor?
3. Yeni bir filmde (n = 0) hibrit benzerlik formülü neye dönüşür?
4. İçerik benzerliği neden yaklaşık 0,14 ile çarpılıyor?
5. `neighbor_graph` negatif benzerlikleri neden atıyor?
