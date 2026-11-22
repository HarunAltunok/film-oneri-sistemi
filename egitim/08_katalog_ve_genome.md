# 08 · Film kataloğu ve Tag Genome (`catalog_ml.py`, `genome.py`)

## Hedef

- Dağınık film başlıklarını düzenli ifadelerle (regex) temizlemek
- Tag Genome'un ne olduğunu ve neden çok değerli olduğunu anlamak
- 13.170 × 1.128'lik etiket matrisinin nasıl kurulduğunu görmek

---

## Bölüm A: Başlık temizleme (`catalog_ml.py`)

### Sorun

MovieLens başlıkları kütüphane kartı gibi yazılmış:

| Ham başlık | Sorun |
|---|---|
| `Matrix, The (1999)` | "The" sona atılmış, yıl başlığın içinde |
| `Seven (a.k.a. Se7en) (1995)` | Alternatif ad parantez içinde |
| `City of God (Cidade de Deus) (2002)` | Orijinal ad parantez içinde |

Web sitesinde "Matrix, The" yazması çirkin; arama yaparken "The Matrix" yazan kullanıcı da bulamaz.

### Düzenli ifade (regex) nedir?

Metinde **desen** arama dili. Benzetme: "Sonunda parantez içinde 4 rakam olan" demek için özel bir alfabe.

| Desen | Anlamı |
|---|---|
| `\s*` | sıfır ya da daha fazla boşluk |
| `\(` `\)` | parantez karakterinin kendisi (`\` "özel anlamını kaldır" demek) |
| `(\d{4})` | 4 rakam; parantez = "bunu yakala, sonra kullanacağım" |
| `[^()]*` | parantez olmayan herhangi karakterler |
| `$` | metnin sonu |
| `^` | metnin başı |
| `(?:...)` | grupla ama yakalama |

### Kod satır satır

```python
22 YEAR_RE = re.compile(r"\s*\((\d{4})(?:[-–]\d{0,4})?\)\s*$")
```
- **Satır 22:** "Sonda, parantez içinde 4 rakam (isteğe bağlı olarak `-2005` gibi bir aralıkla)". Örnek:
  `" (1999)"`. `r"..."` = ham metin; `\` işaretleri olduğu gibi kalsın.

```python
23 ALT_RE = re.compile(r"\s*\(([^()]*)\)\s*$")
```
- **Satır 23:** "Sonda parantez içinde herhangi bir metin". Yıl silindikten sonra kalan `(a.k.a. Se7en)` gibi
  alternatif adları yakalar.

```python
24 ARTICLES = ("The", "A", "An", "Les", "La", "Le", "L'", "Il", "Der", "Die", "Das", "El", "Los", "Las", "Det", "Den")
25 TRAIL_ART_RE = re.compile(r"^(.*), (" + "|".join(re.escape(a) for a in ARTICLES) + r")$")
```
- **Satır 24:** Farklı dillerdeki tanımlıklar (İngilizce "The", Fransızca "Les", Almanca "Der"...).
- **Satır 25:** "Herhangi bir metin, virgül, boşluk, sonra bu tanımlıklardan biri ve son." `"|".join(...)`
  tanımlıkları "veya" (`|`) ile birleştirir: `The|A|An|...`

```python
28 def move_article(t: str) -> str:
29     m = TRAIL_ART_RE.match(t.strip())
30     if not m:
31         return t.strip()
32     body, art = m.groups()
33     return f"{art}{'' if art.endswith(chr(39)) else ' '}{body}"
```
- **Satır 29:** Deseni dene.
- **Satır 30–31:** Uymuyorsa başlığı olduğu gibi döndür.
- **Satır 32:** İki yakalanan parça: gövde (`Matrix`) ve tanımlık (`The`).
- **Satır 33:** Tanımlığı başa al. `chr(39)` = `'` karakteri: Fransızca `L'` tanımlığından sonra boşluk konmaz
  (`L'Avventura`).

```python
36 def clean_title(raw: str) -> tuple[str, int | None, str | None]:
38     s = raw.strip()
39     year = None
40     m = YEAR_RE.search(s)
41     if m:
42         year = int(m.group(1))
43         s = s[: m.start()]
```
- **Satır 40–43:** Yılı bul. `m.group(1)` = ilk yakalanan grup (4 rakam). `s[: m.start()]` = yılın başladığı
  yere kadar olan kısım; yılı başlıktan siler.

```python
44     alt = None
45     m = ALT_RE.search(s)
46     if m and s[: m.start()].strip():
47         alt = m.group(1).strip()
48         alt = re.sub(r"^a\.k\.a\.\s*", "", alt, flags=re.I)
49         s = s[: m.start()]
50     return move_article(s), year, (move_article(alt) if alt else None)
```
- **Satır 46:** Sonda parantez var **ve** parantezden önce bir başlık kalıyorsa (yalnızca parantezden oluşan bir
  başlığı yok etmemek için).
- **Satır 48:** Başındaki "a.k.a." yazısını sil. `flags=re.I` = büyük/küçük harf fark etmez.
- **Satır 50:** (temiz başlık, yıl, alternatif başlık) üçlüsünü döndür.

Gerçek çıktı:
```
Matrix, The (1999) -> ('The Matrix', 1999, None)
Seven (a.k.a. Se7en) (1995) -> ('Seven', 1995, 'Se7en')
City of God (Cidade de Deus) (2002) -> ('City of God', 2002, 'Cidade de Deus')
Toy Story (1995) -> ('Toy Story', 1995, None)
```

```python
58     df = items.merge(movies, on="movieId", how="left").merge(links, on="movieId", how="left")
59     parts = df["title"].map(clean_title)
61     df["title"] = parts.map(lambda x: x[0])
62     df["year"] = parts.map(lambda x: x[1]).astype("Int64")
63     df["alt_title"] = parts.map(lambda x: x[2])
64     df["genres"] = df["genres"].map(lambda g: [] if g == "(no genres listed)" else g.split("|"))
65     df["imdb_id"] = df["imdbId"].map(lambda x: None if pd.isna(x) else f"tt{int(x):07d}")
```
- **Satır 58:** Filtreden geçen filmlere başlık/tür (`movies.csv`) ve TMDB/IMDb numaralarını (`links.csv`) ekle.
  `how="left"`: Soldaki her film kalsın.
- **Satır 59–63:** Her başlığa `clean_title` uygula ve üç parçayı ayrı sütunlara koy. `Int64` (büyük I):
  boş değer (yıl yok) kabul eden tamsayı türü.
- **Satır 64:** `"Adventure|Animation|Children"` → `["Adventure", "Animation", "Children"]`.
- **Satır 65:** IMDb numarasını standart biçime çevir: `114709` → `tt0114709`. `:07d` = 7 haneye sıfırla tamamla.

Sonuç (`reports/catalog_ml/stats.json`): 13.172 film, 3.756 başlıkta tanımlık başa alındı, 1.639 filmde
alternatif ad var, 12 filmde TMDB numarası eksik.

---

## Bölüm B: Tag Genome (`genome.py`)

### Tag Genome nedir?

GroupLens ekibi her film için **1.128 etiketin** her birine 0–1 arası bir puan hesaplamış: "Bu etiket bu filme
ne kadar uyuyor?" Puanlar, kullanıcıların yazdığı etiketlerden, puanlardan ve metin yorumlarından eğitilmiş bir
modelle üretilmiş (Vig, Sen ve Riedl, 2012).

Oyuncak Hikayesi'nin en güçlü 10 etiketi (gerçek):
`toys, computer animation, pixar animation, kids and family, animation, kids, pixar, children, cartoon, animated`

Benzetme: Her filmin **1.128 sorudan oluşan bir kişilik testi** var. "Karanlık mı? 0,12. Komik mi? 0,85.
Pixar mı? 0,99." İki filmin test cevapları benziyorsa içerikleri benzer.

**Neden çok değerli?** Puanlardan bağımsız bir içerik tarifi. Yeni bir filmin puanı yokken bile (etiketleri
bilinirse) benzerlerini bulabiliriz.

### Kod satır satır

```python
25     items = pd.read_parquet(INTERIM / "items_ml.parquet", columns=["item", "movieId"])
26     tags = pd.read_csv(RAW_DIR / "genome-tags.csv").sort_values("tagId").reset_index(drop=True)
27     tags["col"] = np.arange(len(tags), dtype="int32")
```
- **Satır 25:** Filtreden geçen filmler ve iki numarası.
- **Satır 26–27:** 1.128 etiketi sırala ve her birine bir matris sütun numarası (0..1127) ver.

```python
28     scores = pd.read_csv(RAW_DIR / "genome-scores.csv",
29                          dtype={"movieId": "int32", "tagId": "int32", "relevance": "float32"}, engine="pyarrow")
31     scores = scores.merge(items, on="movieId", how="inner")
```
- **Satır 28–29:** 15,5 milyon satırlık dosya: (film, etiket, puan).
- **Satır 31:** `how="inner"`: Yalnızca filtreden geçen filmleri tut ve `item` numarasını ekle.

```python
32     film_items = np.sort(scores["item"].unique())
33     row = np.searchsorted(film_items, scores["item"].to_numpy())
34     col = tags.set_index("tagId").loc[scores["tagId"], "col"].to_numpy()
35     M = np.zeros((len(film_items), len(tags)), dtype=np.float32)
36     M[row, col] = scores["relevance"].to_numpy()
```
- **Satır 32:** Genome'u olan filmlerin numaraları (13.170 film).
- **Satır 33:** Her satırın matristeki satır numarası. `searchsorted`: sıralı listede yerini bul.
- **Satır 34:** Her satırın etiket sütun numarası.
- **Satır 35:** 13.170 × 1.128'lik sıfır matris (59 MB).
- **Satır 36:** Bütün puanları tek seferde doğru hücrelere yerleştir. (Döngü yazsaydık 15 milyon adım sürerdi.)
  Bu satır, numpy'nin **gelişmiş indeksleme** özelliğidir: `M[[0,0,1], [3,5,2]] = [a,b,c]` üç hücreye birden yazar.

```python
42     top_idx = np.argsort(-M, axis=1)[:, :TOP_N]
43     tag_names = tags["tag"].to_numpy()
44     top = pd.DataFrame({"item": film_items.astype("int32"),
45                         "top_tags": [list(tag_names[r]) for r in top_idx]})
```
- **Satır 42:** Her satırı (filmi) büyükten küçüğe sırala, ilk 10 etiketin sütununu al.
- **Satır 45:** Sütun numaralarını etiket adlarına çevir. Web sitesinde ve "neden önerildi?" açıklamasında
  bunlar gösterilir.

```python
48     np.savez_compressed(PROCESSED / "genome.npz", matrix=M, item=film_items.astype("int32"))
```
- **Satır 48:** Matrisi ve satırların film numaralarını sıkıştırılmış numpy dosyasına kaydet.
  Okurken: `g = np.load("genome.npz"); g["matrix"], g["item"]`.

## Çalıştır

```bash
.venv/bin/python -m filmrec.data.catalog_ml
```
```bash
.venv/bin/python -m filmrec.data.genome
```
Beklenen: `Genome: 13170/13172 film (100.0%), 1128 etiket`

## Kendini dene

1. `clean_title("Godfather, The (1972)")` ne döndürür?
2. `YEAR_RE` desenindeki `(\d{4})` parçası neyi yakalar?
3. Tag Genome ile kullanıcıların puanları arasındaki temel fark ne?
4. `M[row, col] = ...` satırı neden döngüden çok daha hızlı?
5. Filtreden geçen 13.172 filmden kaçının Genome'u yok?
