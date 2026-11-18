# Veri Kartı

Bu belge, modelin hangi veriyle ve nasıl hazırlanmış veriyle eğitildiğini anlatır. Tüm sayılar
`reports/*/stats.json` dosyalarından gelir ve `dvc repro` ile yeniden üretilebilir.

## 1. Kaynaklar

| Kaynak | Ne sağlar | Sürüm / tarih | Lisans |
|---|---|---|---|
| **MovieLens 25M** (GroupLens) | Kullanıcı puanları, film adı/türü, TMDB/IMDb numaraları | Kasım 2019 (sabit referans veri seti) | Araştırma ve eğitim için serbest; **yeniden dağıtım ve ticari kullanım yasak**; atıf zorunlu |
| **Tag Genome** (ML-25M içinde) | Her film için 1.128 etikette 0–1 arası uygunluk puanı | ML-25M ile aynı | Aynı |
| **TMDB API** *(anahtar eklenince)* | Türkçe başlık/özet, ekip, oyuncu, afiş, fragman, Türkiye yaş sınırı, nerede izlenir; 2020–2026 yeni filmler | Çekildiği tarih raporlanır | TMDB kullanım koşulları; atıf zorunlu. "Nerede izlenir" verisi JustWatch kaynaklı |

Atıf: F. M. Harper ve J. A. Konstan. 2015. *The MovieLens Datasets: History and Context.* ACM TiiS 5(4).
Tag Genome: J. Vig, S. Sen, J. Riedl. 2012. *The Tag Genome.* ACM TiiS 2(3).

## 2. Ham veri (keşif, `reports/explore`)

| | |
|---|---|
| Puan | 25.000.095 (0,5–5 yıldız, yarım adımlı) |
| Kullanıcı | 162.541 (her biri en az 20 puan; demografik bilgi yok) |
| Puanlanmış film | 59.047 |
| Tarih aralığı | 9 Ocak 1995 – 21 Kasım 2019 |
| Seyreklik | %99,74 (kullanıcı × film matrisinin boş hücre oranı) |
| Ortalama puan / 4+ oranı | 3,53 / %49,8 |
| Kalite | Tekrar eden puan **0**, aralık dışı puan **0** |

Uzun kuyruk belirgin: filmlerin yarısının 6'dan az puanı var, en popüler film 81.491 puan almış.

## 3. Hazırlama adımları (`dvc.yaml`)

```
download ─► explore
    │
    └─► filter ─► catalog_ml ─┬─► tmdb_ml ─┐
          │      genome ──────┼────────────┼─► merge ─► films.parquet
          │                   └─► tmdb_new ┘
          └─► split ─► ratings_{fit,val,test}, eval_users, cold_items
```

Her aşamanın çıktısı **pandera** şemasıyla doğrulanır (`src/filmrec/data/schemas.py`); şemaya uymayan veri bir sonraki aşamaya geçemez.

### 3.1 Filtreleme kararı: neden "film başına en az 50 puan"?

| En az puan | Kalan film | Kalan puan | Genome kapsamı |
|---|---|---|---|
| 1 | 59.047 | %100 | %23,4 |
| 20 | 18.430 | %99,2 | %75,0 |
| **50** | **13.176** | **%98,6** | **%99,98** |
| 100 | 10.326 | %97,8 | %100 |

50 eşiği, puanların yalnızca %1,4'ünü kaybettirirken kalan filmlerin neredeyse tamamında Tag Genome
olmasını sağlar. Böylece KNN için güvenilirlik (yeterli puan) ve içerik bilgisi (Genome) aynı noktada buluşur.
Film ve kullanıcı eşikleri birbirini etkilediği için değişim kalmayana kadar tekrarlandı (k-core, 3 tur).

**Sonuç:** 24.639.412 puan · 162.242 kullanıcı · 13.172 film (puanların %98,6'sı, kullanıcıların %99,8'i korundu).

### 3.2 Düzeltmeler ve eklemeler

| Düzeltme | Örnek | Etkilenen |
|---|---|---|
| Artikel başa alındı | "Matrix, The" → "The Matrix" | 3.756 film |
| Alternatif ad ayrıldı | "Twelve Monkeys (a.k.a. 12 Monkeys)" → ad + alternatif | 1.639 film |
| Yıl başlıktan ayrıldı | "Toy Story (1995)" → "Toy Story", 1995 | tümü |
| Tür listeye çevrildi | "Action\|Sci-Fi" → ["Action", "Sci-Fi"]; "(no genres listed)" → [] | tümü |
| IMDb numarası standartlaştı | 133093 → "tt0133093" | tümü |
| Tag Genome'dan en güçlü 10 etiket | Toy Story → toys, computer animation, pixar animation… | 13.170 film |
| TMDB ile eksik yıl/tür doldurma | TMDB çıkış tarihi ve türleri | anahtar eklenince |

Kalan bilinen sorunlar: 12 filmin TMDB numarası yok, 8 film aynı TMDB numarasını paylaşıyor (MovieLens'te iki ayrı kayıt),
17 filmin yılı ve 38 filmin türü yok; son ikisi TMDB eklenince doldurulacak.

### 3.3 Bölme: zamana dayalı, sızıntısız

Her kullanıcının puanları zamana göre sıralanır; **en yeni %20 → test**, kalanın **en yeni %10'u → doğrulama**.
Model geçmişten öğrenir, geleceği tahmin eder. Rastgele bölme, kullanıcının gelecekteki zevkini eğitimde gösterip sonuçları şişirirdi.

| Parça | Puan | Kullanım |
|---|---|---|
| fit | 17.868.521 | Modelin öğrendiği veri |
| val | 1.905.357 | Ayar seçimi (hiperparametre) |
| test | 4.865.534 | **Yalnızca bir kez**, son raporda |

- Sızıntı kontrolü: her kullanıcıda fit ≤ val ≤ test zaman damgası → **ihlal eden kullanıcı: 0**
- Değerlendirme: rastgele (seed 42) **10.000 test kullanıcısı**
- Yeni film deneyi: filmlerin rastgele **%5'i (658 film)** eğitimden tamamen saklanır
- Testte "beğendi" (4+ puan) oranı: %47,0

## 4. Sınırlılıklar

- Kullanıcılar MovieLens sitesinin gönüllü kullanıcıları; genel izleyici kitlesini temsil etmez, demografik bilgi yok.
- Puanlar 2019'da biter; 2020 sonrası zevk değişimleri veride yok. 2020–2026 filmleri yalnızca TMDB bilgisiyle eklenir (puansız).
- Eşiğin altında kalan 45.875 az puanlı film modelde yok.
- Tag Genome etiketleri İngilizce ve topluluk etiketlerinden makine öğrenmesiyle türetilmiştir; hatalı ya da yanlı etiketler içerebilir.
- MovieLens'in yeniden dağıtım yasağı nedeniyle ham ve işlenmiş veri git deposuna konmaz; herkes `dvc repro` ile kendi kopyasını üretir.
