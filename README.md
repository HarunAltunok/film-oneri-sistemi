# Perde / Beş filmden kişisel önerilere

EBLG463 Yapay Zekâ ve Makine Öğrenimi, Grup 9

[Nihai proje ve sunum V7](perde/portal/README.md) · [27 sahnelik senaryo](perde/portal/Perde-Senaryo-v7.md) · [Önceki HTML sunumu](site/sunum.html) · [Çalıştırma ve prova](perde/README.md) · [Mimari](perde/MIMARI.md) · [Karşılaştırma](deneyler/bes_sirali/KARAR.md) · [Tarayıcı kontrolleri](perde/SUNUM.md)

Beş film seçimiyle Perde, en fazla 50 hibrit KNN adayına 20 farklı SASRec adayı ekler. 34 özellikli LambdaRank adayları sıralar. İlk sekiz film korunur, kalan iki konum seçimlerin temsiline göre belirlenir. Ana modelin dışındaki bir film seçildiğinde geniş katalogdaki dengeli KNN çalışır.

[Güncel beş film değerlendirmesinde](deneyler/bes_sirali/SIRASIZ.md) tarih kullanmadan beş favori seçiyoruz. Eğitim puan matrisi dışındaki 255 kişinin her biri için 10 çekilişte, saklı beğenilerden en az birini ilk onda bulma oranı önceki sürümde %53,37, Perde’de %57,45. Aşağıdaki klasik deneyler farklı bir protokol kullanır.

GitHub kaynaklarında örnek sonuç ve etkileşimli anlatım bulunur. Canlı kataloglu HTML dosyası işlenmiş verilerden yerelde üretilir. Perde kodu, belgeleri ve testlerinde OpenAI Codex, sunum görsellerinde OpenAI görsel üretimi kullanıldı.

## Önceki filmrec deneyleri

MovieLens 25M (25 milyon puan) ve Tag Genome üzerinde, **elle yazılmış** bir KNN öneri sistemi.
Veriden web sitesi paketine kadar her adım **tek komutla, tekrarlanabilir ve ölçülebilir** (DVC + MLflow + pandera + CI).

## Sonuçlar (test kümesi, 10.000 kullanıcı, zamana dayalı bölme)

| Model | NDCG@10 | Precision@10 | Kapsama |
|---|---|---|---|
| Popülerlik (taban çizgisi) | 0,073 | 0,055 | %1,3 |
| User-KNN | 0,126 | 0,095 | %5,4 |
| **Item-KNN** | **0,124** | **0,095** | %17,8 |
| İçerik-KNN (yalnız Tag Genome) | 0,062 | 0,047 | %43,4 |
| **Hibrit-KNN** (bu proje) | **0,124** | **0,095** | **%18,7** |

**Eşleşik bootstrap (%95 güven aralığı):**
- Item-KNN, popülerliği **anlamlı** biçimde geçiyor: +0,051 [+0,048, +0,055] (**+%70**).
- Item-KNN ile User-KNN arasındaki fark anlamlı değil. Item-KNN 3 kat daha fazla filmi önerebiliyor (kapsama) ve film benzerlikleri önceden hesaplanabildiği için web'de çok daha hızlı.
- Bilinen filmlerde hibrit ile klasik KNN **aynı**: −0,0000 [−0,0003, +0,0002].

**Yeni film deneyi** (658 film eğitimden tamamen saklandı, "yeni filmler rafında" sıralama):

| Model | NDCG@10 | Recall@10 |
|---|---|---|
| Klasik Item-KNN | 0,008 | 0,017 |
| **Hibrit-KNN** | **0,112** | **0,196** |

Hibrit, hiç görülmemiş filmleri klasik KNN'den **13 kat daha iyi** sıralıyor; bilinen filmlerde ise hiçbir şey kaybettirmiyor.

**2020–2026 filmleri:** Bu filmlerin Tag Genome'u yok; Genome'larını **TMDB metninden tahmin ediyoruz** (anahtar kelime, tür, yönetmen, oyuncu, özet).
Saklanan filmlerle test edildi: rafta NDCG@10 **0,070**. Genome'suz durumda 0,008 (8,4 kat iyi), gerçek Genome ile 0,112.
Örnek: Toy Story, Kayıp Balık Nemo ve Yukarı Bak seven birine yeni filmler rafı → Soul, Toy Story 5, Inside Out 2.
Yeni filmleri ana listeye sokmanın bir bedeli var (bkz. `reports/evaluate/yeni_film_odunlesimi.png`); bu yüzden sitede yeni filmler ayrı bir rafta gösterilir.

## Yöntem

**Hibrit benzerlik**, bu projenin KNN'i:

```
w_ij  = n_ij / (n_ij + λ)                       n_ij: iki filmi birlikte puanlayan kişi sayısı
s_ij  = w_ij · S_davranış(i,j) + (1 − w_ij) · γ · S_içerik(i,j)
skor(u,i) = Σ_j s_ij · (r_uj − μ_u) · exp(−yaş_uj / τ)      j: i'nin en benzer k komşusundan u'nun puanladıkları
```

- **S_davranış:** Kullanıcı ortalaması çıkarılmış kosinüs (adjusted cosine), 162 bin kullanıcı üzerinden.
- **S_içerik:** Tag Genome vektörlerinin kosinüsü. Her film 1.128 etiketle tanımlı; benzerlik davranış benzerliğinin ölçeğine getiriliyor.
- **Klasik KNN farkı:** Klasik KNN, kanıt azken (n küçük) benzerliği **sıfıra** çeker. Burada benzerlik **içeriğe** çekiliyor. γ = 0 klasik KNN'e eşittir. Hiç puanı olmayan bir filmde benzerlik otomatik olarak saf içerik olur.
- **τ (yakınlık):** Kullanıcının son puanları daha çok sayılır.

Seçilen ayarlar doğrulama kümesinde 72 denemelik ızgara aramasıyla bulundu: **k = 50, λ = 100, γ = 0,25, τ = 365 gün** (`reports/train/`).

**Ölçülüp işe yaramadığı için bırakılanlar:**

| Deneme | Sonuç |
|---|---|
| Satır normalizasyonu | NDCG %27 düştü |
| Ham kosinüs | Adjusted kosinüsten %12 kötü |
| Paydalı puan tahmini formülünü sıralamada kullanmak | İlk prototipte NDCG yarıya düştü |

## Hızlı başlangıç

```bash
make setup        # sanal ortam + bağımlılıklar (uv gerekir)
make all          # dvc repro: veriyi indirir, hazırlar, eğitir, değerlendirir, web paketini çıkarır (~15 dk)
make demo         # komut satırında örnek öneri
make mlflow       # deney arayüzü: http://127.0.0.1:5000
make test         # 25 birim testi
```

Film detayları (Türkçe başlık/özet, afiş, fragman, oyuncular) ve 2020–2026 filmleri için TMDB anahtarı gerekir:

```bash
cp .env.example .env          # TMDB_API_KEY=... satırını doldurun (ücretsiz: themoviedb.org/settings/api)
make tmdb                     # TMDB aşamalarını yeniden çalıştırır, ardından pipeline'ı günceller
```

## Pipeline (`dvc dag`)

```
download ─► explore
   └─► filter ─┬─► catalog_ml ─┬─► tmdb_ml ─┐
               │   genome ─────┼────────────┼─► merge ─► genome_predict ───────┐
               │               └─► tmdb_new ┘                                  │
               └─► split ─► train (fit→val, MLflow) ─► evaluate (test) ─► export (models/)
```

| MLOps özelliği | Nasıl |
|---|---|
| Tekrarlanabilirlik | `dvc repro`: yalnızca değişen aşamalar yeniden çalışır; `dvc.lock` her çıktının özetini tutar |
| Ayarlar kodda değil | `params.yaml`: eşikler, ızgara, seed |
| Veri doğrulama | Her aşama çıktısını pandera şemasına karşı doğrular (`data/schemas.py`) |
| Sızıntı önleme | Zamana dayalı bölme ve otomatik sızıntı kontrolü (0 ihlal) |
| Deney takibi | MLflow: 72 ızgara denemesi ve değerlendirme (`mlflow.db`) |
| Metrik takibi | `dvc metrics show`, `dvc plots show`; metrikler git'te |
| Test ve CI | 25 birim testi (sentetik veri), ruff; GitHub Actions |
| Dokümantasyon | [Veri kartı](docs/VERI_KARTI.md), [Model kartı](docs/MODEL_KARTI.md) |
| Lisans uyumu | MovieLens verisi git'e girmez (yeniden dağıtım yasak); herkes `dvc repro` ile üretir |

## Web sitesi ekibi için

Site 25 milyon puana ihtiyaç duymaz; yalnızca `models/` paketi (~14 MB) yeterli.

```python
from filmrec.recommend import Recommender

rec = Recommender()                                   # models/ paketini yükler
matrix = rec.search("matrix")[0]                      # başlıkta arama (Türkçe başlık dahil)
inception = rec.search("inception")[0]
for r in rec.recommend({matrix: 5.0, inception: 4.5}, n=10):
    print(r["title"], r["year"], r["genres"], r["because"])
# because: [{"title": "...", "share": 0.62, "kind": "davranis", "n_common": 18234, "shared_tags": [...]}]

rec.similar(matrix)       # benzer filmler; her biri "davranis" ya da "icerik" etiketli
rec.popular(20)           # ilk açılışta gösterilecek popüler filmler
rec.new_releases({matrix: 5.0}, n=10)   # yeni filmler rafı (2020–2026)
```

- **Afiş:** `https://image.tmdb.org/t/p/w342{poster_path}` · **Fragman:** `https://www.youtube.com/watch?v={trailer_key}`
- **Katalog:** 14.529 film (13.172 MovieLens + 1.357 yeni, 2020–2026). Yeni filmler için `rec.new_releases(puanlar)` kullanın (ayrı raf; ana listede yer almazlar).
- **Atıf zorunlu:** "This product uses the TMDB API but is not endorsed or certified by TMDB." ve MovieLens / GroupLens.

## Klasör yapısı

```
src/filmrec/
  data/        download, explore, filter, catalog_ml, genome, tmdb*, merge, split, schemas (pandera)
  models/      similarity (hibrit benzerlik), knn (Item/User/Popülerlik), genome_text (metinden Genome), metrics
  train.py     ızgara araması → MLflow
  evaluate.py  test, bootstrap, yeni film deneyi, ödünleşim
  export.py    üretim modeli → models/
  recommend.py çıkarım: öneri, açıklama, benzer filmler, CLI
reports/       her aşamanın metrikleri ve grafikleri (git'te)
docs/          veri kartı, model kartı
tests/         birim testleri
```

## Kaynaklar

- F. M. Harper, J. A. Konstan. 2015. *The MovieLens Datasets: History and Context.* ACM TiiS 5(4).
- J. Vig, S. Sen, J. Riedl. 2012. *The Tag Genome: Encoding Community Knowledge to Support Novel Interaction.* ACM TiiS 2(3).
- B. Sarwar ve ark. 2001. *Item-Based Collaborative Filtering Recommendation Algorithms.* WWW.
- M. Deshpande, G. Karypis. 2004. *Item-Based Top-N Recommendation Algorithms.* ACM TOIS 22(1).
- Kütüphaneler: NumPy, SciPy, pandas, scikit-learn (yalnızca normalizasyon), pandera, DVC, MLflow.
- Yapay zekâ araçları: Bu projenin iskeleti ve kodu Claude (Anthropic) ile birlikte geliştirildi; ekip tarafından incelenip anlaşılmalıdır.

## Lisans

- **Kod:** [MIT Lisansı](LICENSE). Kodu kullanabilir, değiştirebilir ve dağıtabilirsiniz.
- **Veri bu depoda yoktur** ve kendi lisanslarına tabidir:
  - **MovieLens 25M ve Tag Genome** (GroupLens Research, University of Minnesota): araştırma ve eğitim amaçlı
    kullanılabilir, yeniden dağıtılamaz. Bu yüzden ham veri, ondan türetilen model dosyaları (`models/*.parquet`) ve
    ara çıktılar depoya konmaz; herkes `dvc repro` ile kendi bilgisayarında üretir.
    Atıf: F. M. Harper, J. A. Konstan. 2015. *The MovieLens Datasets: History and Context.* ACM TiiS 5(4).
  - **TMDB:** This product uses the TMDB API but is not endorsed or certified by TMDB. Kendi API anahtarınızı
    `.env` dosyasına koyun; anahtar depoya girmez.
