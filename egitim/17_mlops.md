# 17 · MLOps: Projeyi tekrar üretilebilir yapmak (DVC, testler, CI, git)

## Hedef

- "Bende çalışıyordu" sorununun nasıl önlendiğini anlamak
- `dvc.yaml` ile pipeline'ın nasıl tarif edildiğini öğrenmek
- Testlerin ve CI'ın ne işe yaradığını görmek

## Benzetme

Bir pasta tarifi düşün. İyi bir tarif:
1. **Malzemeleri ve miktarları** yazar → `params.yaml`
2. **Adımları sırayla** yazar ve her adımın neye ihtiyaç duyduğunu söyler → `dvc.yaml`
3. **Kontrol noktaları** koyar ("kek kabardı mı?") → testler ve veri kuralları
4. Her değişikliği **tarih defterine** yazar → git
5. Her yeni tarifi bir **tadımcıya** gönderir → CI

**MLOps** (makine öğrenmesi operasyonları) bu düzenin adıdır.

---

## 1. DVC: Pipeline'ın tarifi

`dvc.yaml` her adım için üç şey söyler:

```yaml
  filter:
    cmd: python -m filmrec.data.filter          # ne çalıştırılır
    deps:                                       # neye bağlı (bunlar değişirse yeniden çalış)
      - src/filmrec/data/filter.py
      - src/filmrec/data/schemas.py
      - data/raw/ml-25m/ratings.csv
    params:
      - filter                                  # params.yaml'ın "filter" bölümü
    outs:                                       # ne üretir
      - data/interim/ratings.parquet
      - data/interim/items_ml.parquet
      - data/interim/users.parquet
```

### Sihirli kısım: Yalnızca değişeni yeniden çalıştır

DVC her dosyanın bir parmak izini (MD5) `dvc.lock` dosyasına yazar. `dvc repro` dediğinde:
- `filter.py` değişmediyse, `ratings.csv` değişmediyse ve `params.yaml`'daki `filter` ayarları değişmediyse →
  **atla.**
- `min_item_ratings`'i 50'den 100'e çevirdin → filter **ve ondan sonraki bütün adımlar** yeniden çalışır,
  önceki adımlar (download, explore) çalışmaz.

| Komut | Ne yapar |
|---|---|
| `dvc repro` | Bütün pipeline'ı, yalnızca gerekenleri çalıştırarak güncelle |
| `dvc repro split` | `split` adımına kadar olanları güncelle |
| `dvc status` | Neyin güncel olmadığını göster ("Data and pipelines are up to date" = her şey güncel) |
| `dvc dag` | Adımların bağımlılık şemasını çiz |
| `dvc metrics show` | `reports/*.json` sayılarını tablo olarak göster |

### `metrics` ve `plots`

```yaml
    metrics:
      - reports/split/stats.json:
          cache: false
```
Bu dosyalar küçük olduğu için git'e girer (`cache: false`). Büyük veri dosyaları ise git'e girmez; DVC onları
kendi önbelleğinde tutar. MovieLens lisansı ham verinin yeniden dağıtılmasına izin vermediği için bu ayrım
ayrıca gerekli.

## 2. Tohum (seed): Rastgeleliği dizginlemek

`params.yaml`'da `seed: 42`. Rastgele her seçim (10.000 kullanıcı, 658 saklanan film, User-KNN havuzu) bu
tohumdan türetilir. Bugün de yarın da, senin bilgisayarında da Ahmet'inkinde de **aynı** seçimler yapılır.

## 3. Testler (`tests/`)

Test, "bu fonksiyon doğru çalışıyor mu?" sorusunu **otomatik** cevaplayan küçük bir programdır. MovieLens'e
gerek kalmasın diye testler küçük, uydurma (sentetik) verilerle çalışır.

Örnek (`tests/test_data.py`):
```python
def test_temporal_split_order_and_sizes():
    ...
    etiket = temporal_split(df, test_frac=0.2, val_frac=0.1)
    assert ...   # her kullanıcıda fit < val < test zaman sırası
```
`assert X`: "X doğru olmalı; değilse test başarısız."

25 testin bazıları:

| Test | Neyi kontrol eder |
|---|---|
| `test_clean_title` | "Matrix, The (1999)" → "The Matrix" |
| `test_kcore_removes_until_stable` | Filtre tek turda durmuyor, dengeye kadar devam ediyor |
| `test_temporal_split_order_and_sizes` | Zaman sırası ve parça boyları doğru |
| `test_gamma_zero_is_classic_and_cold_film_gets_content_neighbors` | γ = 0 klasik KNN'e eşit; puansız film içerikten komşu alıyor |
| `test_item_knn_recommends_neighbor_of_liked` | Beğenilen filmin komşusu öneriliyor |
| `test_recency_weight_reduces_old_ratings` | Eski puanların etkisi azalıyor |
| `test_topk_excludes_seen_and_respects_allowed` | İzlenmiş film önerilmiyor |
| `test_recommender_package_roundtrip` | Paket yazılıp okunabiliyor ve öneri veriyor |

Testlerin yakaladığı gerçek hatalar: Ölçek oranının negatif benzerliklerde patlaması, boş satırlarda
`reduceat` hatası, tek PCA bileşeninde Ridge'in düz dizi döndürmesi.

```bash
make test
```
```
25 passed in 1.13s
```

## 4. Kod denetimi (ruff)

```bash
make lint
```
Kullanılmayan değişkenleri, yazım hatalarını ve eski yazımları bulur. Çıktı: `All checks passed!`

## 5. CI: Otomatik tadımcı (`.github/workflows/ci.yml`)

```yaml
on:
  push:                      # her gönderimde
  pull_request:
jobs:
  test:
    runs-on: ubuntu-latest   # GitHub'ın temiz bir Linux bilgisayarında
    steps:
      - uses: actions/checkout@v4                 # kodu indir
      - uses: actions/setup-python@v5             # Python 3.13 kur
        with:
          python-version: "3.13"
      - uses: astral-sh/setup-uv@v6               # uv kur
      - run: uv pip install --system -e ".[dev]"  # kütüphaneleri kur
      - run: ruff check src tests                 # denetle
      - run: pytest -q                            # testleri çalıştır
```
Her `git push` sonrası GitHub, kodu **sıfırdan kurulmuş temiz bir bilgisayarda** test eder. "Bende çalışıyordu"
sorununu yakalar. GitHub'da depo sayfasında yeşil tik = geçti, kırmızı çarpı = bir şey bozuldu.

## 6. git: Tarih defteri

| Komut | Ne yapar |
|---|---|
| `git status` | Hangi dosyalar değişti? |
| `git diff` | Tam olarak ne değişti? |
| `git add dosya` | Bu değişikliği bir sonraki kayda ekle |
| `git commit -m "mesaj"` | Kaydet (bir "fotoğraf" çek) |
| `git push` | GitHub'a gönder |
| `git log --oneline` | Geçmiş kayıtlar |

`.gitignore` dosyası git'in **görmezden geleceği** dosyaları listeler: `.env` (şifre), `.venv` (kurulabilir),
ham veri (lisans), büyük çıktılar.

## 7. Veri ve model kartları (`docs/`)

- `docs/VERI_KARTI.md`: Veri nereden geldi, nasıl işlendi, lisansı ne, sınırlılıkları ne?
- `docs/MODEL_KARTI.md`: Model ne yapar, nasıl ölçüldü, nerede başarısız olur?

İyi bir projede model yalnızca kod değildir; **kullanım kılavuzu ve uyarı etiketi** de vardır.

## Kendini dene

1. `params.yaml`'da `test_frac`'ı değiştirirsen `dvc repro` hangi adımları yeniden çalıştırır?
2. Testler neden MovieLens yerine uydurma veri kullanıyor?
3. CI'ın "bende çalışıyordu" sorununu nasıl yakaladığını anlat.
4. `seed: 42` olmasaydı sonuçlar için ne olurdu?
5. Ham MovieLens verisi neden git'e konmuyor?
