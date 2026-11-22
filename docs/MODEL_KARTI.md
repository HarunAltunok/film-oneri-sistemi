# Model Kartı — Hibrit-KNN (içeriğe doğru büzülen item-KNN)

Tüm sayılar `reports/train/best_params.json` ve `reports/evaluate/metrics.json` dosyalarından gelir; `dvc repro` ile birebir yeniden üretilir.

## Ne yapar?

Bir kullanıcının puanladığı filmlere bakarak izlemediği filmleri sıralar ve her öneri için bir gerekçe verir:
- **Davranış:** "Inception'ı beğenen 28.269 kişi bunu da beğendi."
- **İçerik:** "Ortak özellikler: zaman yolculuğu, düşündürücü."

## Nasıl çalışır?

```
w_ij  = n_ij / (n_ij + λ)
s_ij  = w_ij · S_davranış(i,j) + (1 − w_ij) · γ · S_içerik(i,j)
skor(u,i) = Σ_{j ∈ komşu_k(i)} s_ij · (r_uj − μ_u) · exp(−yaş_uj / τ)
```

| Ayar | Değer | Nasıl seçildi |
|---|---|---|
| Davranış benzerliği | Adjusted kosinüs | Ham kosinüsten %12 iyi (doğrulama) |
| k (komşu) | 50 | Izgara: 50 / 100 / 200 |
| λ (büzülme) | 100 | Izgara: 0 / 25 / 100 |
| γ (içerik ağırlığı) | 0,25 | Izgara: 0 / 0,25 / 0,5 / 1 |
| τ (yakınlık) | 365 gün | Izgara: yok / 365 |
| İçerik ölçeği | 0,141 | Otomatik: tipik davranış ÷ tipik içerik benzerliği |

Izgara araması 72 deneme, doğrulama kümesinde 5.000 kullanıcı üzerinde yapıldı; bütün denemeler MLflow'da kayıtlı.

## Eğitim verisi

MovieLens 25M, filtrelenmiş: 24.639.412 puan · 162.242 kullanıcı · 13.172 film · 1995–2019. Ayrıntılar: [Veri kartı](VERI_KARTI.md).

- **Değerlendirme modeli:** fit + val üzerinde eğitildi, test üzerinde bir kez ölçüldü.
- **Üretim modeli (`models/`):** tüm puanlarla eğitildi.

## Değerlendirme (test, 10.000 kullanıcı, "beğendi" = 4+ puan)

| Model | NDCG@10 | Precision@10 | Recall@10 | Hit@10 | Kapsama |
|---|---|---|---|---|---|
| Popülerlik | 0,0727 | 0,0554 | 0,0556 | 0,317 | 0,013 |
| User-KNN | 0,1263 | 0,0948 | 0,1029 | 0,481 | 0,054 |
| Item-KNN (klasik, γ=0) | 0,1239 | 0,0951 | 0,0910 | 0,471 | 0,178 |
| İçerik-KNN (yalnız Genome) | 0,0620 | 0,0471 | 0,0412 | 0,304 | 0,434 |
| **Hibrit-KNN** | **0,1239** | **0,0949** | **0,0909** | **0,471** | **0,187** |

**Eşleşik bootstrap (1.000 yeniden örnekleme, %95 GA):**

| Karşılaştırma | Fark (NDCG@10) | GA | Sonuç |
|---|---|---|---|
| Item-KNN − Popülerlik | +0,0512 | [+0,0479, +0,0548] | Anlamlı |
| Item-KNN − User-KNN | −0,0024 | [−0,0054, +0,0006] | Anlamlı değil |
| Hibrit − Item-KNN | −0,0000 | [−0,0003, +0,0002] | Anlamlı değil |
| İçerik-KNN − Popülerlik | −0,0107 | [−0,0139, −0,0075] | Anlamlı (içerik tek başına popülerlikten kötü) |

### Yeni film deneyi

Filmlerin %5'i (658 film) eğitimden tamamen saklandı; 3.948 kullanıcı bu filmlerden en az birini testte beğenmiş.

| Model | Yeni filmler rafında NDCG@10 | Raf Recall@10 | Tüm katalogda Recall@10 |
|---|---|---|---|
| Popülerlik | 0,008 | 0,017 | 0,000 |
| Item-KNN (klasik) | 0,008 | 0,017 | 0,000 |
| İçerik-KNN | 0,112 | 0,196 | 0,029 |
| **Hibrit-KNN** | **0,112** | **0,196** | 0,000 |

### Ödünleşim: yeni filmleri ana listeye sokmak

Yeni filmlere ayrı bir içerik ağırlığı (γ_yeni) verildiğinde:

| γ_yeni | Yeni filmler, tüm katalogda recall@10 | Genel NDCG@10 |
|---|---|---|
| (γ ile aynı) | 0,000 | 0,1217 |
| 1 | 0,005 | 0,1200 |
| 2 | 0,048 | 0,1042 |
| 4 | 0,174 | 0,0416 |

**Karar:** Ana liste genel kaliteyi korur (γ_yeni = γ). Yeni filmler ayrı bir "yeni filmler" rafında hibrit skoruyla sıralanır.

## Yeni filmler (2020–2026): TMDB metninden tahmini Genome

Yeni filmlerin MovieLens puanı ve Tag Genome'u yok. Eski filmlerden "metin → Genome" ilişkisi öğrenilip yeni filmlere
uygulanıyor (`models/genome_text.py`, DVC aşaması `genome_predict`):

- **Özellikler:** TF-IDF; anahtar kelimeler, tür, yönetmen, ilk 5 oyuncu, dil, on yıl ve İngilizce özet.
- **Tahmin:** (a) Ridge regresyon ile Genome'un 128 boyutlu PCA özeti, (b) metince en benzer 50 eski filmin Genome ortalaması (metin-KNN); ikisinin ortalaması.
- **Kapsam:** 13.037 Genome'lu filmle eğitildi, 1.359 Genome'suz film için tahmin üretildi.

**Doğrulama** (Genome'lu filmlerin %10'u saklandı):

| Yöntem | Kosinüs (gerçek Genome ile) | İçerik komşusu örtüşmesi @50 |
|---|---|---|
| Ortalama Genome (taban) | 0,000 | 0,004 |
| Metin-KNN | 0,597 | 0,304 |
| Ridge | 0,633 | 0,350 |
| **Ortalama (seçilen)** | **0,648** | **0,353** |

**Uçtan uca** (658 film puanı ve Genome'u ile birlikte saklandı; "yeni filmler rafında" sıralama, NDCG@10):

| Genome kaynağı | NDCG@10 | Recall@10 |
|---|---|---|
| Yok | 0,008 | 0,017 |
| **TMDB metninden tahmin** | **0,070** | **0,121** |
| Gerçek Genome (üst sınır) | 0,112 | 0,196 |

Tahmini Genome, Genome'suz duruma göre 8,4 kat iyi ve gerçek Genome'un sağladığı faydanın yaklaşık %62'sine ulaşıyor.

**Rafta TMDB popülerliği:** Raf skoru `z(içerik skoru) + β · z(log TMDB oy sayısı)`.

| β | NDCG@10 | Kapsama |
|---|---|---|
| 0 | 0,070 | %4,7 |
| 0,5 | 0,079 | %4,4 |
| **1 (seçilen)** | **0,087** | **%4,2** |
| 2 | 0,102 | %3,2 |

⚠️ TMDB oy sayıları bugüne ait; 2019 öncesi test için gelecekten bilgi taşıdıkları için bu tablo **iyimserdir**.
Gerçek kullanımda, 2020–2026 filmleri için bugünkü oy sayıları meşru bir bilgidir. β = 1, doğruluğu artırırken
kişiselleştirmeyi korur. Saf popülerlik daha yüksek NDCG verir, ama herkese aynı ~10 filmi önerir.

## Yorum

1. **KNN çalışıyor:** Popülerliğe göre +%70, istatistiksel olarak anlamlı.
2. **User-KNN ile Item-KNN eşit doğrulukta.** Item-KNN tercih edildi: 3,3 kat daha geniş katalog kapsaması, önceden hesaplanabilen film komşulukları (web'de hızlı) ve "şu filmi beğendiğin için" türünden doğal açıklamalar.
3. **Hibritin değeri bilinen filmlerde değil, yeni filmlerde.** 162 bin kullanıcıda bilinen filmler için davranış verisi zaten bol; içerik ek bilgi taşımıyor ama zarar da vermiyor. Hiç görülmemiş filmlerde hibrit, klasik KNN'den 13 kat iyi sıralıyor.
4. **Yakınlık ağırlığı (τ = 365 gün)** her ayarda doğrulama NDCG'sini yaklaşık %2,5 artırdı: zevkler zamanla değişiyor.

## Sınırlılıklar ve riskler

- **Popülerlik yanlılığı:** Önerilerin yaklaşık %99'u en popüler %20 filmden geliyor (`head_share` = 0,988). Kapsama %18,7.
- **Çevrimdışı değerlendirme:** Kullanıcının test döneminde puanladığı filmler ölçülüyor. Önerilen ama izlenmemiş bir film "yanlış" sayılır; gerçek beğeni ancak canlı testle (A/B) ölçülebilir.
- **Yeni kullanıcı:** En az birkaç puan gerekir; hiç puanı yoksa popüler filmler gösterilir.
- **Açıklamalar modelin gerekçesidir, nedensel değildir.** Kullanıcının neden beğendiğini değil, modelin neden önerdiğini anlatır.
- **2020 sonrası filmler:** Genome'ları metinden tahmin ediliyor; gerçek Genome'un faydasının yaklaşık %62'si. Bazı raf önerileri az bilinen filmlere kayabiliyor (ör. bilim kurgu sevene "The Great Flood").
- **Veri:** 2019'da biten, gönüllü MovieLens kullanıcılarına ait puanlar; genel kitleyi temsil etmez.

## Kullanım

```python
from filmrec.recommend import Recommender
rec = Recommender()
rec.recommend({rec.search("matrix")[0]: 5.0}, n=10)
```

```python
rec.new_releases({rec.search("toy story")[0]: 5.0}, n=10)   # yeni filmler rafı (2020–2026)
```

Paket: `models/neighbors.parquet` (14.529 film, film başına 50 komşu, benzerlik bileşenleriyle), `models/items.parquet`, `models/model_card.json`.
