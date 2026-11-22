# Film Öneri Sistemi: Sıfırdan Sona Eğitim Seti

Bu eğitim seti, **hiç bilmeyen birinin** bu projeyi baştan sona anlayıp kendisi de yapabilmesi için yazıldı.
"Küçük bir çocuk bile takip edebilsin" diye her kavram önce günlük hayattan bir benzetmeyle anlatılıyor, sonra
küçük sayılarla elle hesaplanıyor, en sonda gerçek kodda **satır satır** gösteriliyor.

> Bütün örnek çıktılar gerçekten çalıştırılarak alındı (19 Kasım 2026). Satır numaraları bugünkü koda göredir;
> kod sadeleştirildikçe birkaç satır kayabilir, anlatılan mantık değişmez.

## Nasıl çalışmalı?

1. **Sırayla git.** Her bölüm bir öncekinin üstüne kurulur.
2. **Kodu yan yana aç.** VS Code'da solda eğitim dosyası, sağda anlatılan kod dosyası açık olsun.
3. **Her "Çalıştır" kutusunu sen de çalıştır.** Çıktın eğitimdekine benziyorsa doğru yoldasın.
4. **Bölüm sonundaki "Kendini dene" sorularını cevaplamadan geçme.** Cevaplar `20_alistirmalar.md` dosyasında.
5. Takıldığın kelimeyi `00_sozluk.md` dosyasında ara.

Tahmini süre: günde 1–2 saat çalışırsan **2–3 hafta**.

## İçindekiler

| # | Bölüm | Ne öğreneceksin | Kod dosyası |
|---|---|---|---|
| 00 | [Sözlük](00_sozluk.md) | Bütün terimler, A'dan Z'ye | — |
| 01 | [Büyük resim](01_buyuk_resim.md) | Öneri sistemi nedir, projenin haritası | — |
| 02 | [Kurulum](02_kurulum.md) | Bilgisayarı hazırlama, proje iskeleti | `pyproject.toml`, `Makefile` |
| 03 | [Python araçları](03_python_araclari.md) | Python, numpy, pandas, seyrek matris | — |
| 04 | [Gereken matematik](04_matematik.md) | Vektör, kosinüs, ortalama, log, üs | — |
| 05 | [Ayarlar ve veri indirme](05_ayarlar_ve_indirme.md) | Proje nasıl ayar okur, veri nasıl iner | `config.py`, `download.py` |
| 06 | [Veriyi tanımak](06_veriyi_tanima.md) | Keşif, grafikler, eşik seçimi | `explore.py` |
| 07 | [Filtre ve veri kuralları](07_filtre_ve_kurallar.md) | k-core filtresi, veri doğrulama | `filter.py`, `schemas.py` |
| 08 | [Katalog ve Tag Genome](08_katalog_ve_genome.md) | Başlık temizleme, etiket matrisi | `catalog_ml.py`, `genome.py` |
| 09 | [TMDB ve birleştirme](09_tmdb_ve_birlestirme.md) | API'den veri çekme, tek katalog | `tmdb*.py`, `merge.py` |
| 10 | [Zamana göre bölme](10_zamana_gore_bolme.md) | Eğitim, doğrulama, test; sızıntı | `split.py` |
| 11 | [Benzerlik](11_benzerlik.md) | Kosinüs, adjusted kosinüs, hibrit | `similarity.py` |
| 12 | [KNN modelleri](12_knn_modelleri.md) | Item-KNN, User-KNN, popülerlik | `knn.py` |
| 13 | [Ölçmek](13_olcme.md) | NDCG, Hit, kapsama, bootstrap | `metrics.py`, `data_io.py` |
| 14 | [Ayar arama ve değerlendirme](14_ayar_ve_degerlendirme.md) | Izgara araması, test, yeni film deneyi | `train.py`, `evaluate.py` |
| 15 | [Yeni filmler (2020–2026)](15_yeni_filmler.md) | Metinden etiket tahmini | `genome_text.py`, `genome_predict.py` |
| 16 | [Paket ve öneri motoru](16_paket_ve_oneri.md) | Web sitesine teslim, `Recommender` | `export.py`, `recommend.py` |
| 17 | [MLOps](17_mlops.md) | DVC, testler, CI, git | `dvc.yaml`, `tests/`, `ci.yml` |
| 18 | [Sinir ağı denemesi](18_sinir_agi.md) | SASRec ve HSTU'nun mantığı | `deneyler/sinir_agi/` |
| 19 | [Sıfırdan yap](19_sifirdan_yap.md) | 50 satırlık kendi öneri sistemin + projeyi baştan kurma | — |
| 20 | [Alıştırmalar ve cevaplar](20_alistirmalar.md) | Bütün "Kendini dene" soruları ve cevapları | — |
| 21 | [Kilit sorular](21_kilit_sorular.md) | Öğrenirken sorulan 23 soru: matris, adjusted kosinüs, oy, hibrit örnekleri | — |

## Bölümlerin yapısı

Her bölüm aynı sırayla ilerler:

- **Hedef:** Bu bölümün sonunda ne bileceksin?
- **Benzetme:** Kavram, günlük hayattan bir örnekle.
- **Elle deneyelim:** Küçük sayılarla, kâğıt kalemle yapılabilecek hesap.
- **Kod satır satır:** Gerçek dosyadan parçalar ve her satırın açıklaması.
- **Çalıştır:** Komut ve gerçek çıktı.
- **Kendini dene:** 3–5 soru.

## Projenin tek cümlelik özeti

> 162 bin kişinin verdiği 25 milyon film puanından **hangi filmlerin birbirine benzediğini** öğreniyoruz. Sen
> birkaç film beğenince, beğendiklerine **en çok benzeyen** filmleri sana öneriyoruz (K-en yakın komşu = KNN).
> Hiç puanı olmayan yeni filmler için de filmlerin **içerik etiketlerinden** benzerlik kuruyoruz.
