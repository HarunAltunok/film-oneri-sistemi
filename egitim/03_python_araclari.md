# 03 · Python araçları: Python, numpy, pandas, seyrek matris

## Hedef

Projede sürekli karşına çıkacak Python yapılarını tanımak. Bu bölümü bitirince kodu okurken
"bu işaret ne demek?" diye takılmayacaksın.

Denemek için terminalde `.venv/bin/python` yaz (ya da VS Code'da yeni bir `.py` dosyası aç), örnekleri
yapıştır.

---

## 1. Python'un temel parçaları

| Yapı | Örnek | Anlamı |
|---|---|---|
| Değişken | `k = 50` | `k` adında bir kutu, içinde 50 |
| Liste | `filmler = ["Up", "Nemo"]` | Sıralı kutular. `filmler[0]` → `"Up"` (sayma 0'dan başlar!) |
| Sözlük | `p = {"Up": 5, "Nemo": 4}` | Ad → değer eşleşmesi. `p["Up"]` → `5` |
| Demet (tuple) | `(3, 4)` | Değiştirilemez liste |
| Küme (set) | `{"Up", "Nemo"}` | Tekrarsız topluluk; "içinde var mı?" sorusu çok hızlı |
| Fonksiyon | `def topla(a, b): return a + b` | Adı olan, tekrar kullanılabilir iş |
| Sınıf | `class ItemKNN: ...` | Veri + o veriyle çalışan fonksiyonlar bir arada |
| f-string | `f"k={k}"` → `"k=50"` | Metnin içine değişken yerleştirme |

### Projede sık görülen özel yazımlar

```python
from __future__ import annotations
```
Her dosyanın başında var. "Tip ipuçlarını (ör. `-> dict`) hemen değerlendirme." Eski Python sürümleriyle
uyum için. Davranışı etkilemez.

```python
def params() -> dict[str, Any]:
```
`-> dict[str, Any]` bir **tip ipucudur**: "Bu fonksiyon sözlük döndürür." Python bunu zorlamaz; okuyana
yardımcı olur.

```python
if __name__ == "__main__":
    sys.exit(main())
```
Neredeyse her dosyanın sonunda var. "Bu dosya **doğrudan çalıştırıldıysa** `main()` fonksiyonunu çağır.
Başka bir dosya bunu `import` ettiyse çağırma." `sys.exit(0)` "başarılı bitti", `sys.exit(1)` "hata var" demek.
DVC adımın başarılı olup olmadığını bu sayıdan anlar.

```python
@cache
def params(): ...
```
`@` ile başlayan satır bir **dekoratördür**: fonksiyona ek özellik ekler. `@cache`: "Bu fonksiyonu ilk
çağırışta hesapla, sonra hep aynı sonucu hatırla."

```python
@dataclass
class Components:
    S_cf: np.ndarray
    N: np.ndarray
```
`@dataclass`: "Bu sınıf yalnızca veri tutan bir kutu; `__init__` fonksiyonunu benim yerime yaz."

```python
x = a if kosul else b              # tek satırda if
kareler = [i * i for i in range(4)]   # liste üretme: [0, 1, 4, 9]
while block := f.read(chunk):      # "mors operatörü": oku, ata, boş değilse devam et
```

```python
for u, r in zip(kullanicilar, oneriler, strict=True):
```
`zip` iki listeyi yan yana yürütür; `strict=True` "uzunlukları farklıysa hata ver" demek (sessiz hataları önler).

---

## 2. numpy: Hızlı sayı dizileri

numpy, sayı listelerini **çok hızlı** işler. 25 milyon puanı Python listesiyle işlemek dakikalar, numpy ile
saniyeler sürer.

```python
import numpy as np
a = np.array([3, 1, 2])
print(a * 2, a.sum(), a.mean(), a.argsort(), np.argsort(-a))
```
Çıktı:
```
[6 2 4] 6 2.0 [1 2 0] [0 2 1]
```
- `a * 2`: Her elemanı 2 ile çarpar (döngü yazmadan!). Buna **vektörleştirme** denir.
- `a.argsort()` → `[1 2 0]`: "Küçükten büyüğe sıralasaydım, önce 1. konumdaki (1), sonra 2. konumdaki (2),
  sonra 0. konumdaki (3) gelirdi." Sıralanmış **değerleri** değil, **konumları** verir.
- `np.argsort(-a)` → `[0 2 1]`: Eksi işaretiyle **büyükten küçüğe** sıralama. Projede "en yüksek skorlu
  filmler" hep böyle bulunur.

```python
M = np.array([[1, 2], [3, 4]])
print(M.shape, M[1, 0], M.T.tolist(), (M @ M).tolist())
```
Çıktı:
```
(2, 2) 3 [[1, 3], [2, 4]] [[7, 10], [15, 22]]
```
- `M.shape` → `(2, 2)`: 2 satır, 2 sütun.
- `M[1, 0]` → `3`: 1. satır (ikinci), 0. sütun (ilk).
- `M.T`: **Devrik** (transpose); satırlar sütun olur.
- `M @ M`: **Matris çarpımı**. `@` işareti projede çok geçer: benzerlik hesabının kalbi budur (Bölüm 11).

Projede sık kullanılan diğer numpy fonksiyonları:

| Fonksiyon | Ne yapar |
|---|---|
| `np.zeros((3, 4))` | 3×4'lük, hepsi sıfır matris |
| `np.argpartition(-S, k)` | En büyük k elemanın konumunu bulur ama kendi aralarında sıralamaz (argsort'tan hızlı) |
| `np.take_along_axis(S, idx, axis=1)` | Her satırdan, `idx`'teki konumlardaki değerleri alır |
| `np.searchsorted(dizi, x)` | Sıralı dizide x'in yerini bulur |
| `np.where(kosul, a, b)` | Koşul doğruysa a, değilse b |
| `np.repeat([1, 2], 3)` | `[1 1 1 2 2 2]` |
| `np.diff([0, 2, 5])` | Ardışık farklar: `[2 3]` |
| `np.random.default_rng(42)` | Tohumu 42 olan rastgele sayı üreteci |
| `np.exp(x)`, `np.log2(x)`, `np.log1p(x)` | e üzeri x, 2 tabanlı log, log(1 + x) |

---

## 3. pandas: Tablolar

```python
import pandas as pd
df = pd.DataFrame({"user": [0, 0, 1, 1, 1], "film": ["A", "B", "A", "C", "B"], "puan": [5, 3, 4, 2, 5]})
print(df)
```
```
   user film  puan
0     0    A     5
1     0    B     3
2     1    A     4
3     1    C     2
4     1    B     5
```
Soldaki 0–4 sayıları **index**tir (satır numarası).

| Kod | Çıktı | Anlamı |
|---|---|---|
| `df["film"].value_counts().to_dict()` | `{'A': 2, 'B': 2, 'C': 1}` | Her film kaç kez geçiyor |
| `df.groupby("user")["puan"].mean().to_dict()` | `{0: 4.0, 1: 3.67}` | Her kullanıcının ortalama puanı |
| `df[df["puan"] >= 4]` | 0., 2. ve 4. satırlar | Koşula uyan satırları seç (filtreleme) |
| `df.groupby("user").cumcount().tolist()` | `[0, 1, 0, 1, 2]` | Her kullanıcının kaçıncı satırı (0'dan) |

`cumcount` çok önemli: Bölüm 10'daki zamana göre bölme tamamen buna dayanıyor.

Projede sık geçen diğer pandas işlemleri:

| Kod | Anlamı |
|---|---|
| `pd.read_csv(yol)` / `pd.read_parquet(yol)` | Dosyadan tablo oku |
| `df.to_parquet(yol, index=False)` | Tabloyu parquet olarak kaydet |
| `df.merge(diger, on="movieId", how="left")` | İki tabloyu ortak sütundan birleştir (Excel'deki DÜŞEYARA gibi) |
| `df["s"].isin(liste)` | Her satır için "değeri listede mi?" (True/False) |
| `df["s"].map(fonksiyon)` | Her değere fonksiyon uygula |
| `df.sort_values(["user", "ts"])` | Önce kullanıcıya, sonra zamana göre sırala |
| `pd.concat([df1, df2])` | Tabloları alt alta ekle |
| `pd.factorize(seri, sort=True)` | Farklı değerlere 0, 1, 2... numarası ver |
| `df.to_numpy()` | Tabloyu numpy dizisine çevir |

---

## 4. Seyrek matris (scipy.sparse)

Puan tablosunu kullanıcı × film matrisi olarak düşün: 162.242 satır × 13.172 sütun = **2,1 milyar hücre**.
Ama yalnızca 24,6 milyonu dolu; **%98,8'i boş**. Hepsini saklamak 8,5 GB bellek ister.

**Seyrek matris** yalnızca dolu hücreleri saklar. Benzetme: Bir sınıfın oturma planını çizmek yerine yalnızca
"Ayşe: 2. sıra 3. sütun" diye dolu yerleri listelemek.

```python
import scipy.sparse as sp
R = sp.csr_matrix(([5, 3, 4], ([0, 0, 1], [0, 1, 2])), shape=(2, 4))
print(R.toarray())
print("nnz", R.nnz, "data", R.data, "indices", R.indices, "indptr", R.indptr)
```
```
[[5 3 0 0]
 [0 0 4 0]]
nnz 3 data [5 3 4] indices [0 1 2] indptr [0 2 3]
```
- `sp.csr_matrix((değerler, (satırlar, sütunlar)), shape=...)`: "0. satır 0. sütunda 5, 0. satır 1. sütunda 3,
  1. satır 2. sütunda 4" diye matris kur.
- `nnz` (number of non-zeros): dolu hücre sayısı (3).
- **CSR** biçimi üç dizi tutar:
  - `data`: dolu değerler, satır satır → `[5 3 4]`
  - `indices`: her değerin sütunu → `[0 1 2]`
  - `indptr`: her satırın `data` içinde nerede başladığı → `[0 2 3]`. 0. satır `data[0:2]`, 1. satır `data[2:3]`.

`indptr` hilesi projede sık geçer: `np.diff(R.indptr)` her satırdaki dolu hücre sayısını verir (her kullanıcının
kaç puan verdiği).

---

## 5. Dosya yolları (pathlib)

```python
from pathlib import Path
ROOT = Path("/Users/harun/Desktop/filmönerisi")
RAW = ROOT / "data" / "raw"          # "/" işareti klasörleri birleştirir
RAW.mkdir(parents=True, exist_ok=True)   # klasörü oluştur; varsa hata verme
```

## 6. Kayıt (logging)

```python
log = get_logger("filter")
log.info("tur %d: %s", 1, {"films": 13176})
```
Çıktı: `02:13:38 INFO filter | tur 1: {'films': 13176}`. `print` gibidir ama saati, önemini (INFO, WARNING,
ERROR) ve hangi adımdan geldiğini de yazar. `%d` yerine sayı, `%s` yerine metin konur.

## Kendini dene

1. `np.argsort(-np.array([0.2, 0.9, 0.5]))` ne döndürür?
2. `df.groupby("user").cumcount()` bir kullanıcının ilk puanına hangi sayıyı verir?
3. CSR matriste `indptr = [0, 3, 3, 5]` ise 1. satırda (ikinci satır) kaç dolu hücre var?
4. `if __name__ == "__main__":` satırı neden var?
5. Puan tablosunu neden normal (yoğun) numpy matrisi yerine seyrek matris olarak tutuyoruz?
