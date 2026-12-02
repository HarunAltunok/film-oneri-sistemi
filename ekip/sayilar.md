# Sayılar: tek kaynak

Sunumda, web sitesinde, videoda ve raporda kullanılacak bütün sayılar bu dosyadadır. **Başka yerden sayı almayın,
uydurmayın, yuvarlarken buradakine sadık kalın.** Her satırda sayının geldiği dosya yazılı.
Son doğrulama: 19 Kasım 2026.

## 1. Veri

| Ne | Sayı | Kaynak |
|---|---|---|
| MovieLens 25M puan sayısı | **25.000.095** | `reports/explore/stats.json` |
| Kullanıcı | 162.541 | aynı |
| Puan almış film | 59.047 | aynı |
| Tarih aralığı | 9 Ocak 1995 – 21 Kasım 2019 | aynı |
| Puan ölçeği | 0,5 – 5 yıldız (yarım yıldız adımlarla) | MovieLens |
| Ortalama puan | 3,53 | aynı |
| 4 ve üstü puan oranı | %49,8 | aynı |
| Tablonun boş oranı (filtreden önce) | %99,74 | aynı |
| Tag Genome etiket sayısı | **1.128** | aynı |

### Filtreleme (film ≥ 50 puan, kullanıcı ≥ 20 puan)

| Ne | Önce | Sonra | Korunan |
|---|---|---|---|
| Puan | 25.000.095 | **24.639.412** | %98,6 |
| Film | 59.047 | **13.172** | %22,3 |
| Kullanıcı | 162.541 | **162.242** | %99,8 |

Kaynak: `reports/filter/stats.json`. **Ana fikir:** filmlerin %78'i atıldı ama puanların yalnızca %1,4'ü gitti.
Atılan filmler çok az puanlanmış, uzun kuyruktaki filmler. 50 eşiğinde kalan filmlerin **%99,98'inin** Genome
etiketi var (`reports/explore/stats.json`, `item_thresholds`).

### TMDB zenginleştirmesi (`reports/tmdb_ml/stats.json`, `reports/tmdb_new/stats.json`)

| Ne | Sayı |
|---|---|
| TMDB'de bulunan MovieLens filmi | 13.035 / 13.156 |
| Afişi olan | %99,98 |
| Fragmanı olan | %92 |
| Türkçe özeti olan | %73 |
| Türkçe başlığı olan | %65 |
| **Yeni filmler (2020–2026, TMDB'de 500'den fazla oy)** | **1.357** |
| Yıllara göre | 2020: 238 · 2021: 251 · 2022: 232 · 2023: 207 · 2024: 182 · 2025: 149 · 2026: 98 |
| TMDB verisinin çekildiği gün | 18 Kasım 2026 |
| **Toplam katalog** | **14.529 film** (13.172 MovieLens + 1.357 yeni) |

### Zamana dayalı bölme (`reports/split/stats.json`)

| Parça | Puan | Oran | Ne için |
|---|---|---|---|
| Eğitim (fit) | 17.868.521 | %72,5 | Model benzerlikleri buradan öğrenir |
| Doğrulama (val) | 1.905.357 | %7,7 | Ayar seçimi |
| Test | 4.865.534 | %19,7 | Raporlanan sonuçlar, bir kez ölçülür |
| Zaman sızıntısı olan kullanıcı | **0** | | |
| Değerlendirme kullanıcısı | 10.000 (rastgele, sabit tohum) | | |

## 2. Model

| Ne | Değer | Kaynak |
|---|---|---|
| Model | Hibrit item-KNN ("içeriğe doğru büzülen") | `models/model_card.json` |
| Komşu sayısı k | 50 | aynı |
| Büzülme λ | 100 | aynı |
| İçerik ağırlığı γ | 0,25 | aynı |
| Yakınlık ağırlığı τ | 365 gün | aynı |
| Denenen ayar | 72 (3 k × 3 λ × 4 γ × 2 τ) | `params.yaml`, `reports/train/grid.csv` |
| Web paketi | 14.529 film × 50 komşu = 726.450 benzerlik satırı (~23 MB) | `models/` |
| Paketin yüklenme süresi | ~0,1 saniye | ölçüldü (Mac) |

Formül:

```
w_ij = n_ij / (n_ij + λ)                              n_ij: iki filmi birlikte puanlayan kişi sayısı
s_ij = w_ij · S_davranış + (1 − w_ij) · γ · S_Genome
skor(u, i) = Σ_j s_ij · (r_uj − μ_u) · exp(−yaş_uj / τ)
```

## 3. Sonuçlar (test, 10.000 kullanıcı; ilgili film = puan ≥ 4)

Kaynak: `reports/evaluate/metrics.json`

| Model | NDCG@10 | Hit@10 | Kapsama |
|---|---|---|---|
| Popülerlik (taban çizgisi) | 0,073 | %31,7 | %1,3 |
| İçerik-KNN (yalnız Genome) | 0,062 | %30,4 | %43,4 |
| User-KNN | 0,126 | %48,1 | %5,4 |
| **Item-KNN** | **0,124** | **%47,1** | **%17,8** |
| **Hibrit-KNN** (sitede kullanılan) | **0,124** | **%47,1** | **%18,7** |

Nasıl okunur:
- **NDCG@10:** Kullanıcının gerçekten beğendiği filmler ilk 10 öneride kaç tane ve ne kadar üstte? 0 ile 1 arası.
- **Hit@10:** İlk 10 öneride en az bir beğenilen film çıkan kullanıcı oranı. Item-KNN'de neredeyse **her iki
  kullanıcıdan birinde** ilk 10'da beğeneceği bir film var.
- **Kapsama:** Önerilerde kataloğun yüzde kaçı görünüyor. Popülerlik hep aynı filmleri önerir (%1,3).

İstatistiksel test (eşleşik bootstrap, 1.000 tekrar, %95 güven aralığı):

| Karşılaştırma | Fark | %95 GA | Anlamlı mı? |
|---|---|---|---|
| Item-KNN − Popülerlik | +0,051 | [+0,048, +0,055] | **Evet**, yaklaşık **%70 daha iyi** |
| Item-KNN − User-KNN | −0,002 | [−0,005, +0,001] | Hayır (berabere) |
| Hibrit − Item-KNN | −0,00003 | [−0,0003, +0,0002] | Hayır (bilinen filmlerde aynı) |

## 4. Yeni film deneyi (`reports/evaluate/metrics.json`, `cold_start`)

Filmlerin %5'i (**658 film**) eğitimden tamamen saklandı: model bu filmlere ait hiçbir puan görmedi. Sonra
"yeni filmler rafında" bu filmleri ne kadar doğru sıralayabildiği ölçüldü (3.948 kullanıcı).

| Yöntem | Raf NDCG@10 |
|---|---|
| Klasik KNN / popülerlik | **0,008** (puanı olmayan filmi hiç tanıyamaz) |
| Hibrit, gerçek Genome ile | **0,112** |
| Hibrit, **TMDB metninden tahmin edilen** Genome ile | **0,070** |
| Aynısı + TMDB popülerliği (β = 1) | 0,087 (iyimser, aşağıdaki nota bakın) |

- Genome tahmininin doğrulaması (`reports/genome_predict/stats.json`): tahmin ile gerçek Genome arasındaki kosinüs
  benzerliği **0,65**. Ortalama Genome tahmini 0,00 veriyor.
- **Not:** TMDB oy sayıları bugüne ait, yani test anında bilinmeyecek bir bilgi içeriyor. Bu yüzden 0,087 iyimser.
  Sunumda 0,070 kullanılmalı; 0,087 ancak bu notla birlikte söylenmeli.

## 5. Sinir ağı denemesi (`deneyler/sinir_agi/sonuclar/`)

| Model | Doğrulama NDCG@10 | Test NDCG@10 | Item-KNN ile fark (%95 GA) |
|---|---|---|---|
| **SASRec** (seçilen) | 0,171 | **0,152** (+%23) | +0,028 [+0,024, +0,033], anlamlı |
| HSTU | 0,170 | 0,155 (+%25) | +0,031 [+0,026, +0,035], anlamlı |
| Item-KNN (karşılaştırma) | — | 0,124 | — |

| | Hit@10 | Kapsama | head_share |
|---|---|---|---|
| SASRec | %55,0 | %45,0 | %91 |
| HSTU | %56,1 | %41,1 | %92 |
| Item-KNN | %47,1 | %17,8 | %99 |

- Eğitimi Ahmet yaptı (RTX 5070 Ti, CUDA; 2026-12-01). Erken durdurma: SASRec en iyi epoch 30, HSTU 26.
  Ayarlar ikisinde aynı: dizi uzunluğu 200, boyut 128, 2 katman, 2 dikkat kafası, dropout 0,2.
- **Seçim doğrulamaya göre:** SASRec (val 0,1710 > 0,1701). HSTU testte biraz daha iyi çıktı ama test'e bakarak
  seçim yapılmaz. İkisinin farkı çok küçük.
- Item-KNN sayıları `reports/evaluate/metrics.json` ile birebir aynı: aynı 9.785 kullanıcı, aynı ölçüm.
- Ön deneme (verinin %12'si) sonuçları **raporlanmaz**; yalnızca kodun öğrendiğini doğrulamak içindi.

## 6. Söylenmemesi gerekenler

- "En yüksek doğruluk" denmez: KNN ailesi içinde ayarlanmış en iyi model.
- "Puan tahmin ediyor" denmez: model sıralama yapar; ölçtüğümüz şey ilk 10 listenin kalitesi.
- "Gerçek kullanıcılarla test ettik" denmez: test, 2019'a kadarki gerçek puanlarla yapılan çevrimdışı bir ölçüm.
- 0,087 notsuz kullanılmaz (bkz. bölüm 4).

## 7. Öğretici örneklerin sayıları (sunum "vurucu anlar" için)

Son doğrulama: 20 Kasım 2026. Model sayıları `models/neighbors.parquet` dosyasından (export, bütün veri).

| Ne | Sayı | Kaynak |
|---|---|---|
| Kullanıcı × film matrisi | 162.242 × 13.172 = **2,1 milyar** hücre, **%1,15** dolu | `data/interim/ratings.parquet` |
| Toy Story / Pulp Fiction sütunu dolu hücre | 57.293 (%35) / 79.649 (%49) | aynı |
| Aynı puanlar CSV / parquet | ~650 MB / ~150 MB | `data/raw/ml-25m/ratings.csv`, `data/interim/ratings.parquet` |
| Filtrenin attığı kullanıcı (20 film kuralı) | 299 (162.541 → 162.242) | `reports/filter/stats.json` |
| En çok puan veren kullanıcı | 32.202 puan | `reports/explore/stats.json` |
| 4 kişilik örnek: Toy Story–Testere ham / adjusted kosinüs | **+0,82 / −0,89** | `egitim/21_kilit_sorular.md` (oyuncak veri, gerçek kod) |
| Toy Story → Oyuncak Hikayesi 2 benzerliği | 0,367 (21.410 ortak izleyici, w = 0,995) | `models/neighbors.parquet` |
| Oy örneği (Toy Story 5, Up 5, Saw 1) | Oyuncak Hikayesi 2 +0,674 · VOL-İ +0,651 · Testere −0,42 | aynı |
| Wings of Courage ↔ Across the Sea of Time | davranış 0,198 · 9 ortak izleyici · w = 0,083 · hibrit **0,026** | aynı |
| İçerik ölçeği | **0,141** (tipik S_cf ≈ 0,08 / tipik S_g ≈ 0,54) | `reports/train/best_params.json` |
| Yeni filmlerin kümelenmesi (ÇÖZÜLECEK) | katalogda %9,3 · yeni filmlerin komşularında **%54** · Ters Yüz 2 → Ters Yüz 49. sıra | `models/neighbors.parquet` |

Not: Model yeniden eğitildiğinde (sadeleştirme sonrası `dvc repro`) bu satırlar yeniden doğrulanmalı.
