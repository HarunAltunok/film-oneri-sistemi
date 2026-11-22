# 05 · Ayarlar ve veri indirme (`config.py`, `download.py`, `params.yaml`)

## Hedef

- Bütün dosyaların ortak kullandığı `config.py`'yi satır satır anlamak
- Ayarların neden `params.yaml` dosyasında tutulduğunu bilmek
- MovieLens'in nasıl indirilip doğrulandığını görmek

## Benzetme

`config.py` evin **anahtar dolabıdır**: Hangi oda nerede (klasör yolları), ev kuralları ne (ayarlar), gizli
şifre nerede (TMDB anahtarı). Her oda (adım) bu dolaba bakar; kimse yolu kendi kafasına göre yazmaz.

---

## `params.yaml`: Bütün ayarlar tek yerde

```yaml
seed: 42
filter:
  min_item_ratings: 50
  min_user_ratings: 20
split:
  test_frac: 0.2
  ...
```

YAML, girintiyle yazılmış bir sözlüktür. Python'da şuna dönüşür:
`{"seed": 42, "filter": {"min_item_ratings": 50, "min_user_ratings": 20}, ...}`

**Neden ayarlar kodda değil de burada?** Üç neden:
1. Bir ayarı değiştirmek için koda dokunmak gerekmez.
2. DVC bu dosyayı izler: `min_item_ratings` değişirse yalnızca ondan etkilenen adımlar yeniden çalışır.
3. Raporlarda "hangi ayarlarla elde edildi?" sorusunun cevabı tek dosyada.

---

## `src/filmrec/config.py` satır satır

```python
1  """Yollar, parametreler, gizli anahtarlar ve kucuk G/C yardimcilari. Tum asamalar buradan okur."""
```
- **Satır 1:** Üç tırnak arasındaki metin **docstring**'dir: dosyanın ne işe yaradığını anlatır. Kod değildir.
  (Koddaki Türkçe karakterler eski bir alışkanlıkla ASCII yazılmış: "kucuk" = "küçük".)

```python
2  from __future__ import annotations
4  import json
5  import logging
6  import os
7  from functools import cache
8  from pathlib import Path
9  from typing import Any
11 import yaml
```
- **Satır 4–11:** Kullanılacak araçları içeri al. `json` JSON dosyaları, `logging` kayıt mesajları, `os` ortam
  değişkenleri, `cache` sonucu hatırlama, `Path` dosya yolları, `Any` "her tür" tip ipucu, `yaml` params.yaml
  okuma içindir.

```python
13 ROOT = Path(__file__).resolve().parents[2]
```
- **Satır 13:** Projenin kök klasörünü bul.
  - `__file__` = bu dosyanın yolu: `.../filmönerisi/src/filmrec/config.py`
  - `.resolve()` = tam (mutlak) yol yap.
  - `.parents[0]` = `filmrec/`, `.parents[1]` = `src/`, `.parents[2]` = `filmönerisi/`. İşte kök.
  - **Neden böyle?** Proje hangi bilgisayarda, hangi klasörde olursa olsun yollar doğru çıkar. `"/Users/harun/..."`
    yazsaydık Ahmet'in bilgisayarında çalışmazdı.

```python
15 RAW = ROOT / "data" / "raw"
16 RAW_ZIP = RAW / "ml-25m.zip"
17 RAW_DIR = RAW / "ml-25m"
18 INTERIM = ROOT / "data" / "interim"
19 PROCESSED = ROOT / "data" / "processed"
20 CACHE = ROOT / "data" / "cache"
21 REPORTS = ROOT / "reports"
22 MODELS = ROOT / "models"
```
- **Satır 15–22:** Bütün klasörlerin adresleri. Büyük harfle yazılan değişkenler **sabit** demektir (değişmez).
  - `raw`: ham, dokunulmamış veri
  - `interim`: ara ürünler
  - `processed`: modelin kullanacağı son veri
  - `cache`: TMDB'den gelen ham yanıtlar (tekrar indirmemek için)

```python
25 @cache
26 def params() -> dict[str, Any]:
27     with open(ROOT / "params.yaml", encoding="utf-8") as f:
28         return yaml.safe_load(f)
```
- **Satır 25:** `@cache`: Dosyayı yalnızca ilk çağrıda oku, sonra hatırla.
- **Satır 26:** Fonksiyon tanımı. Hiç girdi almaz, sözlük döndürür.
- **Satır 27:** `with open(...) as f`: Dosyayı aç; blok bitince otomatik kapat. `encoding="utf-8"`: Türkçe
  karakterler bozulmasın.
- **Satır 28:** YAML metnini Python sözlüğüne çevir. `safe_load` güvenli sürümdür (dosyadaki zararlı kodu
  çalıştırmaz).
- Kullanım: `params()["filter"]["min_item_ratings"]` → `50`

```python
31 def tmdb_key() -> str | None:
32     """TMDB anahtarini .env ya da ortam degiskeninden okur. Degeri asla loglamaz."""
33     try:
34         from dotenv import load_dotenv
36         load_dotenv(ROOT / ".env")
37     except ImportError:
38         pass
39     key = os.environ.get("TMDB_API_KEY", "").strip()
40     return key or None
```
- **Satır 31:** Ya metin (anahtar) ya da `None` (anahtar yok) döndürür.
- **Satır 33–38:** `try/except`: "Dene; `dotenv` kütüphanesi yoksa hata verme, devam et."
- **Satır 36:** `.env` dosyasındaki `TMDB_API_KEY=...` satırını okuyup ortam değişkeni yap.
  **`.env` git'e girmez** (`.gitignore`'da yazılı): şifre GitHub'a sızmasın.
- **Satır 39:** Ortam değişkenini oku; yoksa boş metin. `.strip()` baştaki ve sondaki boşlukları siler.
- **Satır 40:** `key or None`: Anahtar boşsa `None` döndür.

```python
43 def get_logger(name: str) -> logging.Logger:
44     logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s | %(message)s",
45                         datefmt="%H:%M:%S")
46     return logging.getLogger(name)
```
- **Satır 44–45:** Mesajların biçimi: saat, seviye, kaynak, mesaj. Örnek: `02:13:38 INFO filter | tur 1: ...`
- **Satır 46:** Adı verilen kaydediciyi döndür.

```python
49 def write_json(path: Path, obj: Any) -> None:
50     path.parent.mkdir(parents=True, exist_ok=True)
51     path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=_json_default), encoding="utf-8")
```
- **Satır 50:** Dosyanın klasörü yoksa oluştur.
- **Satır 51:** Python nesnesini JSON metnine çevirip yaz. `indent=2` okunaklı girinti, `ensure_ascii=False`
  Türkçe karakterleri olduğu gibi yaz. `default=_json_default`: JSON'un tanımadığı türleri (numpy sayıları)
  ne yapacağını söyler.

```python
54 def read_json(path: Path) -> Any:
55     return json.loads(path.read_text(encoding="utf-8"))
```
- **Satır 55:** JSON dosyasını oku, Python sözlüğüne çevir.

```python
58 def _json_default(o: Any) -> Any:
59     try:
60         import numpy as np
62         if isinstance(o, np.integer):
63             return int(o)
64         if isinstance(o, np.floating):
65             return float(o)
66         if isinstance(o, np.ndarray):
67             return o.tolist()
68     except ImportError:
69         pass
70     return str(o)
```
- **Satır 58:** Başındaki `_` "bu fonksiyon dosyanın iç işidir" demektir.
- **Satır 62–67:** numpy tamsayısını Python `int`'ine, numpy ondalığını `float`'a, numpy dizisini listeye çevir.
  JSON bunları doğrudan bilmez.
- **Satır 70:** Başka bir şeyse metne çevir.

---

## `src/filmrec/data/download.py` satır satır

```python
21 FILES = ["ratings.csv", "movies.csv", "tags.csv", "links.csv", "genome-scores.csv", "genome-tags.csv"]
```
- **Satır 21:** Zip'ten çıkarılacak 6 dosya:

| Dosya | İçinde ne var |
|---|---|
| `ratings.csv` | userId, movieId, rating, timestamp: 25 milyon satır (678 MB) |
| `movies.csv` | movieId, title, genres: film adları ve türleri |
| `tags.csv` | Kullanıcıların filmlere yazdığı serbest etiketler (projede kullanılmıyor) |
| `links.csv` | movieId → imdbId, tmdbId eşleşmesi (TMDB'ye köprü) |
| `genome-scores.csv` | movieId, tagId, relevance: Tag Genome puanları |
| `genome-tags.csv` | tagId → etiket adı (1.128 etiket) |

```python
25 def md5sum(path, chunk: int = 1 << 20) -> str:
26     h = hashlib.md5()
27     with open(path, "rb") as f:
28         while block := f.read(chunk):
29             h.update(block)
30     return h.hexdigest()
```
- **Satır 25:** `1 << 20` = 2²⁰ = 1.048.576 bayt = 1 MB. Dosyayı 1 MB'lık parçalarla okuyacağız.
- **Satır 26:** MD5 "parmak izi" hesaplayıcısı. Dosyanın tek bir baytı bile değişse parmak izi tamamen değişir.
- **Satır 27:** `"rb"` = ikili (binary) okuma.
- **Satır 28:** Mors operatörü: "1 MB oku, `block`'a koy; boş değilse döngüye devam et."
- **Satır 29:** Her parçayı hesaplayıcıya ekle. 250 MB'lık dosya belleğe tek seferde yüklenmez.
- **Satır 30:** Parmak izini 32 karakterlik metin olarak döndür.

```python
33 def fetch(url: str, dest) -> None:
34     log.info("Indiriliyor: %s", url)
35     tmp = dest.with_suffix(dest.suffix + ".part")
36     with requests.get(url, stream=True, timeout=60) as r:
37         r.raise_for_status()
38         with open(tmp, "wb") as f:
39             shutil.copyfileobj(r.raw, f, length=1 << 20)
40     tmp.rename(dest)
```
- **Satır 35:** Önce `ml-25m.zip.part` adıyla indir.
- **Satır 36:** `stream=True`: Dosyayı parça parça indir. `timeout=60`: 60 saniye yanıt gelmezse vazgeç.
- **Satır 37:** Sunucu hata verdiyse (404, 500) dur.
- **Satır 39:** İnternetten gelen akışı 1 MB'lık parçalarla dosyaya kopyala.
- **Satır 40:** İndirme **bitince** adı değiştir. **Neden?** İnternet yarıda kesilirse yarım dosya
  `ml-25m.zip` adını almaz; bir sonraki çalıştırma onu "tamam" sanmaz.

```python
43 def expected_md5(url: str) -> str:
44     md5_path = RAW_ZIP.with_name(RAW_ZIP.name + ".md5")
45     if not md5_path.exists():
46         fetch(url + ".md5", md5_path)
47     return md5_path.read_text().split()[0].strip().lower()
```
- **Satır 44–46:** GroupLens, zip'in yanında `ml-25m.zip.md5` dosyası da yayınlar. Onu indir.
- **Satır 47:** Dosyadaki ilk kelime beklenen parmak izidir.

```python
50 def main() -> int:
51     url = params()["data"]["url"]
52     RAW_ZIP.parent.mkdir(parents=True, exist_ok=True)
53     if not RAW_ZIP.exists():
54         fetch(url, RAW_ZIP)
56     want, got = expected_md5(url), md5sum(RAW_ZIP)
57     if want != got:
58         log.error("MD5 uyusmuyor ...", want, got)
59         return 1
60     log.info("MD5 dogrulandi: %s", got)
```
- **Satır 51:** Adres `params.yaml`'dan: `https://files.grouplens.org/datasets/movielens/ml-25m.zip`
- **Satır 53–54:** Zip yoksa indir; varsa tekrar indirme (zaman kazan).
- **Satır 56–59:** Beklenen ve bulunan parmak izini karşılaştır. Uyuşmazsa `1` (hata) döndür ve dur. Bozuk
  veriyle 2 saat çalışıp yanlış sonuç almaktansa hemen durmak iyidir.

```python
62     RAW_DIR.mkdir(parents=True, exist_ok=True)
63     with zipfile.ZipFile(RAW_ZIP) as zf:
64         for name in FILES:
65             target = RAW_DIR / name
66             with zf.open(f"ml-25m/{name}") as src, open(target, "wb") as dst:
67                 shutil.copyfileobj(src, dst, length=1 << 20)
68             log.info("  %-18s %8.1f MB", name, target.stat().st_size / 1e6)
69     return 0
```
- **Satır 63:** Zip dosyasını aç.
- **Satır 64–67:** 6 dosyanın her birini zip'in içinden okuyup `data/raw/ml-25m/` klasörüne yaz.
- **Satır 68:** Her dosyanın boyutunu MB olarak yaz. `%-18s`: 18 karakterlik sola yaslı alan.
- **Satır 69:** `0` = başarılı.

## Çalıştır

```bash
.venv/bin/python -m filmrec.data.download
```
`-m filmrec.data.download`: "filmrec paketinin data klasöründeki download modülünü çalıştır." Zip zaten varsa
yalnızca MD5 kontrol edilir ve dosyalar açılır.

## Kendini dene

1. `ROOT = Path(__file__).resolve().parents[2]` satırı neden sabit bir yol yazmaktan daha iyi?
2. İndirme neden önce `.part` uzantılı dosyaya yapılıyor?
3. MD5 kontrolü başarısız olursa `main()` ne döndürür, DVC bunu nasıl anlar?
4. `.env` dosyası neden git'e girmez?
5. `@cache` olmasa `params()` her çağrıldığında ne olurdu?
