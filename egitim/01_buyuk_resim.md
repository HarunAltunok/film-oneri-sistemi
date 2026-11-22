# 01 · Büyük resim: Ne yapıyoruz, neden?

## Hedef

Bu bölümün sonunda şunları bileceksin:
- Öneri sistemi nedir ve neden gerekir?
- "Benzerlik" ile nasıl öneri yapılır?
- Bu projedeki bütün adımlar hangi sırayla çalışır?

## Benzetme: Film bilen arkadaşın

Bir arkadaşın var, adı Ayşe. Sen "Oyuncak Hikayesi'ni çok sevdim" diyorsun. Ayşe şöyle düşünüyor:

> "Oyuncak Hikayesi'ni seven arkadaşlarımın çoğu **Kayıp Balık Nemo**'yu da sevmişti. O zaman bunu da sever."

İşte bu bir **öneri sistemi**. Ayşe'nin kafasında iki şey var:

1. **Hangi filmlerin birbirine benzediği:** Aynı kişiler sevdiyse benzerdir.
2. **Senin neyi sevdiğin:** Sen söyledin.

Bilgisayar da aynısını yapar; tek farkı Ayşe'nin 20 arkadaşı yerine **162 bin kişinin** puanlarına bakmasıdır.

## İki çeşit benzerlik

| Çeşit | Soru | Örnek |
|---|---|---|
| **Davranış benzerliği** (işbirlikçi filtreleme) | Bu iki filmi **aynı kişiler** sevmiş mi? | Kara Şövalye ile Başlangıç'ı 28.269 kişi birlikte puanlamış ve benzer puanlar vermiş. |
| **İçerik benzerliği** | Bu iki filmin **konusu, etiketleri** benziyor mu? | İkisi de "karanlık", "zekice kurgu", "Christopher Nolan" etiketli. |

Davranış benzerliği genellikle daha güçlüdür. Ama **yeni çıkmış bir filmi henüz kimse puanlamamıştır**; o zaman
yalnızca içeriğe bakabiliriz. Bizim projemiz ikisini birleştirir (bu yüzden adı **hibrit**).

## KNN ne demek?

**K-en yakın komşu** (İngilizcesi: K-Nearest Neighbors). Bir filmin "komşuları", ona en çok benzeyen filmlerdir.
K = 50 dersek her film için en benzer 50 filmi saklarız. Öneri yaparken yalnızca bu komşulara bakarız.

```
                Kayıp Balık Nemo (0,83)
                       │
Yukarı Bak (0,74) ── Oyuncak Hikayesi ── Oyuncak Hikayesi 2 (0,90)
                       │
                 Sevimli Canavarlar (0,80)
```
(Sayılar örnek; gerçek değerleri Bölüm 11'de hesaplayacağız.)

## Elle deneyelim

Dört arkadaşın beş filme verdiği puanlar (5 = çok sevdim, 1 = hiç sevmedim, boş = izlemedi):

| | Oyuncak Hikayesi | Kayıp Balık Nemo | Yukarı Bak | Yaratık | Cinnet |
|---|---|---|---|---|---|
| Ayşe | 5 | 5 | 4 | | 1 |
| Ali | 4 | 5 | 5 | 1 | |
| Can | 1 | | 2 | 5 | 5 |
| Ece | | 1 | | 4 | 5 |

Gözle bak:
- Oyuncak Hikayesi'ne yüksek puan verenler (Ayşe, Ali), Nemo'ya ve Yukarı Bak'a da yüksek vermiş. **Benzer filmler.**
- Yaratık'a yüksek verenler (Can, Ece), Cinnet'e de yüksek vermiş. **Benzer filmler.**
- Oyuncak Hikayesi ile Cinnet'e verilen puanlar zıt. **Benzemiyorlar.**

Yeni biri gelse ve "Oyuncak Hikayesi'ni sevdim" dese, ona **Nemo** ve **Yukarı Bak** öneririz.
Bu tablo bütün eğitim boyunca "oyuncak veri setimiz" olacak.

## Projenin haritası (pipeline)

Bütün iş, sırayla çalışan adımlardan oluşur. Her adım bir öncekinin çıktısını okur.

```
 1. download        MovieLens 25M'i indir (250 MB zip)              → data/raw/
 2. explore         Veriyi tanı: kaç puan, kaç film, grafikler      → reports/explore/
 3. filter          Az puanlı filmleri ve kullanıcıları at          → data/interim/ratings.parquet
 4. catalog_ml      Film başlıklarını temizle                       → data/interim/catalog_ml.parquet
 5. genome          Tag Genome etiket matrisini hazırla             → data/processed/genome.npz
 6. tmdb_ml         TMDB'den Türkçe başlık, afiş, özet çek          → data/interim/tmdb_ml.parquet
 7. tmdb_new        2020–2026 yeni filmleri bul                     → data/interim/tmdb_new.parquet
 8. merge           Hepsini tek film kataloğunda birleştir          → data/processed/films.parquet
 9. genome_predict  Yeni filmlerin etiketlerini metinden tahmin et  → data/processed/genome_pred.npz
10. split           Puanları zamana göre eğitim/doğrulama/test böl  → data/processed/ratings_*.parquet
11. train           72 ayarı dene, en iyisini doğrulamada seç       → reports/train/
12. evaluate        Testte bir kez ölç, rakiplerle karşılaştır      → reports/evaluate/
13. export          Web sitesi için küçük model paketi üret         → models/
```

Sonra web sitesi `models/` klasörünü kullanarak `recommend.py` ile öneri yapar.

Bu adımların hepsini tek komut çalıştırır: `dvc repro` (Bölüm 17).

## Klasör yapısı

```
filmönerisi/
├── params.yaml          bütün ayarlar (eşikler, k, λ, γ, τ ...)
├── dvc.yaml             pipeline'ın tarifi (hangi adım neyi okur, neyi yazar)
├── pyproject.toml       projenin kimliği ve gerekli kütüphaneler
├── Makefile             kısa komutlar (make test, make demo ...)
├── src/filmrec/         BÜTÜN KOD BURADA
│   ├── config.py        yollar ve ayar okuma
│   ├── data/            veri adımları (1–10)
│   ├── models/          benzerlik, KNN, ölçüm
│   ├── train.py         ayar arama (11)
│   ├── evaluate.py      değerlendirme (12)
│   ├── export.py        paket (13)
│   └── recommend.py     öneri motoru (web sitesi bunu kullanır)
├── tests/               otomatik testler
├── data/                veriler (git'e girmez)
├── reports/             sayılar ve grafikler
├── models/              web sitesine giden model paketi
├── docs/                veri kartı, model kartı
├── ekip/                sunum, web, video rehberleri
├── deneyler/            sinir ağı denemesi (ana projenin dışında)
└── egitim/              ŞU AN OKUDUĞUN EĞİTİM SETİ
```

## Ana sonuç (şimdiden bil, sonra nasıl bulunduğunu öğreneceksin)

| Yöntem | NDCG@10 (ne kadar iyi sıralıyor) |
|---|---|
| Herkese popüler filmleri öner | 0,073 |
| **Bizim KNN** | **0,124**, yani yaklaşık **%70 daha iyi** |

## Kendini dene

1. Davranış benzerliği ile içerik benzerliği arasındaki fark ne?
2. Yeni çıkmış bir filmde neden davranış benzerliği kullanamayız?
3. KNN'deki "K" neyi gösterir? Projede K kaç?
4. Pipeline'da "split" adımı neden "train" adımından önce gelmek zorunda?
