# 02 · Kurulum: Bilgisayarı hazırlamak

## Hedef

- Python, uv, git ve VS Code'u kurmak
- Projeyi bilgisayarına almak ve sanal ortam oluşturmak
- `pyproject.toml` ve `Makefile` dosyalarını satır satır anlamak

## Benzetme: Mutfak hazırlığı

Yemek yapmadan önce tezgâhı toplar, malzemeleri çıkarırsın. Programlamada da önce **araçları** kurarız:

| Araç | Mutfaktaki karşılığı | Ne işe yarar |
|---|---|---|
| **Python** | Ocak | Kodumuzu çalıştıran program |
| **uv** | Alışveriş arabası | Kütüphaneleri (numpy, pandas...) hızlıca indirip kurar |
| **Sanal ortam (.venv)** | Bu yemeğe özel tencere | Bu projenin kütüphaneleri başka projelerle karışmasın |
| **git** | Tarif defteri ve geçmişi | Kodun her halini saklar, geri dönmeyi sağlar |
| **VS Code** | Tezgâh | Kodu yazdığın, okuduğun program |
| **Terminal** | Mutfak sesli komutları | Komut yazıp çalıştırdığın siyah pencere |

## Adım adım kurulum (macOS)

Terminali aç (Spotlight → "Terminal"). Her satırı ayrı ayrı yaz ve Enter'a bas.

**1. Homebrew** (Mac için uygulama yükleyicisi; varsa atla):

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

**2. git, uv ve VS Code:**

```bash
brew install git uv
```

```bash
brew install --cask visual-studio-code
```

**3. Projeyi al** (GitHub'dan; depo özel olduğu için erişim izni gerekir):

```bash
git clone https://github.com/HarunAltunok/film-oneri-sistemi.git filmönerisi
```

```bash
cd filmönerisi
```

**4. Sanal ortam ve kütüphaneler** (tek komut):

```bash
make setup
```

Bu komut arkada iki şey yapar (Makefile'da yazılı, aşağıda açıklıyoruz):
`uv venv .venv --python 3.13` ve `uv pip install -e ".[mlops,dev]"`.

**5. Çalıştığını kontrol et:**

```bash
make test
```

Beklenen çıktı (son satır):
```
25 passed in 1.13s
```

25 test geçtiyse kurulum tamamdır.

**6. VS Code'da aç:**

```bash
code .
```

VS Code'da sağ altta Python yorumlayıcısı sorulursa `./.venv/bin/python` seç.

> **Windows'ta:** Python'u python.org'dan kur, `pip install uv`, sonra `py -3.13 -m venv .venv` ve
> `.venv\Scripts\activate`, ardından `pip install -e ".[mlops,dev]"`. `make` komutları yerine Makefile'daki
> komutları elle yaz.

---

## `pyproject.toml` satır satır

Bu dosya projenin **kimlik kartıdır**: adı, sürümü, hangi kütüphanelere ihtiyaç duyduğu.

```toml
1  [build-system]
2  requires = ["setuptools>=68"]
3  build-backend = "setuptools.build_meta"
```
- **Satır 1–3:** "Bu projeyi kurulabilir bir paket hâline getirmek için `setuptools` aracını kullan." Bu sayede
  `pip install -e .` komutu çalışır ve her yerden `import filmrec` diyebiliriz.

```toml
5  [project]
6  name = "filmrec"
7  version = "0.2.0"
8  description = "EBLG463 bonus final: MovieLens 25M + Tag Genome + TMDB ile KNN tabanli film oneri sistemi"
9  requires-python = ">=3.11"
```
- **Satır 6:** Paketin adı `filmrec`. Kodda `from filmrec.config import ...` derken bu adı kullanırız.
- **Satır 7:** Sürüm numarası.
- **Satır 9:** En az Python 3.11 gerekir.

```toml
10 dependencies = [
11     "numpy>=2.0",          # sayı dizileri, matrisler
12     "pandas>=2.2",         # tablolar
13     "pyarrow>=16",         # parquet dosyaları ve hızlı CSV okuma
14     "scipy>=1.13",         # seyrek matrisler
15     "scikit-learn>=1.5",   # normalize, PCA, Ridge, TF-IDF
16     "matplotlib>=3.9",     # grafikler
17     "pandera>=0.20",       # veri kuralları
18     "pyyaml>=6",           # params.yaml okumak
19     "python-dotenv>=1.0",  # .env dosyasındaki gizli anahtarı okumak
20     "requests>=2.32",      # internetten indirme (MovieLens, TMDB)
21 ]
```
- **Satır 10–21:** Projenin **her zaman** ihtiyaç duyduğu kütüphaneler. `>=2.0` "en az 2.0 sürümü" demek.
  (Sağdaki yorumları dosyada görmezsin; burada açıklama için ekledik.)

```toml
23 [project.optional-dependencies]
24 mlops = ["dvc>=3.50", "mlflow>=2.15"]
25 dev = ["pytest>=8", "ruff>=0.6"]
27 nn = ["torch>=2.7"]
```
- **Satır 23–27:** İsteğe bağlı paket grupları. `pip install -e ".[dev]"` yazınca test araçları da kurulur.
  - `mlops`: pipeline ve deney kaydı araçları (Bölüm 17).
  - `dev`: geliştirici araçları. `pytest` testleri çalıştırır, `ruff` kod yazım hatalarını bulur.
  - `nn`: sinir ağı denemesi için PyTorch (Bölüm 18).

```toml
29 [tool.setuptools.packages.find]
30 where = ["src"]
```
- **Satır 29–30:** "Kodlar `src/` klasörünün içinde." Bu düzene **src layout** denir; testlerin yanlışlıkla
  kurulmamış kodu kullanmasını önler.

```toml
32 [tool.pytest.ini_options]
33 testpaths = ["tests"]
```
- **Satır 32–33:** `pytest` yalnızca `tests/` klasörüne baksın.

```toml
35 [tool.ruff]
36 line-length = 120
37 target-version = "py311"
39 [tool.ruff.lint]
41 select = ["E", "F", "B", "UP"]
42 ignore = ["E741"]
```
- **Satır 35–42:** Kod denetçisi `ruff`'ın ayarları. Bir satır en fazla 120 karakter olsun. `E` yazım
  hatalarını, `F` kullanılmayan değişkenleri, `B` sık yapılan hataları, `UP` eski Python yazımlarını yakalar.
  `E741` ("l" gibi karışabilen değişken adı) kuralı kapalı.

```toml
44 [tool.pyright]
47 typeCheckingMode = "off"
```
- **Satır 44–47:** VS Code'un tip denetimi kapalı; pandas/numpy'de çok fazla yanlış alarm veriyordu.

## `Makefile` satır satır

`Makefile` uzun komutlara kısa adlar verir. `make test` yazınca arkada uzun komut çalışır.

```make
2  PY := .venv/bin/python
3  export PATH := $(CURDIR)/.venv/bin:$(PATH)
```
- **Satır 2:** `PY` adında bir kısaltma: sanal ortamdaki Python.
- **Satır 3:** Sanal ortamın programlarını (dvc, mlflow) önce ara.

```make
8  setup:            ## sanal ortam + tum bagimliliklar
9  	uv venv .venv --python 3.13
10 	uv pip install --python $(PY) -e ".[mlops,dev]"
```
- **Satır 8:** `setup` hedefinin adı. `##` sonrası açıklamadır.
- **Satır 9:** Python 3.13 ile `.venv` klasöründe sanal ortam oluştur.
- **Satır 10:** Projeyi **düzenlenebilir** (`-e`) kur. Düzenlenebilir kurulumda kodu değiştirdiğin anda yeniden
  kurmana gerek kalmaz.

```make
12 data:             ## veri pipeline'i
13 	dvc repro split merge
15 train:
16 	dvc repro train
18 evaluate:
19 	dvc repro evaluate
21 all:
22 	dvc repro
```
- **Satır 12–22:** Pipeline'ın parçalarını çalıştıran kısayollar. `dvc repro X`: "X adımını ve ondan önce
  gerekenleri, yalnızca değişmişse yeniden çalıştır."

```make
27 test:
28 	$(PY) -m pytest -q
30 lint:
31 	$(PY) -m ruff check src tests
```
- **Satır 27–31:** Testleri ve kod denetimini çalıştırır.

```make
39 demo:
40 	$(PY) -m filmrec.recommend --like "Matrix" --like "Inception" --like "Interstellar" --dislike "Titanic"
```
- **Satır 39–40:** Komut satırından bir öneri örneği gösterir.

## Çalıştır

```bash
make demo
```

İlk satırlar şuna benzer (beğenilen filmler ve öneriler):
```
  + The Matrix (1999)
  + Inception (2010)
  + Interstellar (2014)
  - Titanic (1997)

 1. The Dark Knight (2008) - Action, Crime, Drama
     cunku: Başlangıç [davranis, 28,269 ortak izleyici]; Matrix [davranis, 32,318 ortak izleyici]; ...
 2. The Prestige (2006) - Drama, Mystery, Sci-Fi
```

## Kendini dene

1. Sanal ortam neden gerekli? Olmasa ne olurdu?
2. `pip install -e .` komutundaki `-e` ne işe yarar?
3. `pyproject.toml` dosyasında `dev` grubu neden ayrı tutulmuş?
4. `make test` komutu arkada hangi komutu çalıştırır?
