# Canlı demo senaryoları

Aşağıdaki üç profil **19 Kasım 2026'da gerçek modelle denendi.** Listeler aynen bu sırayla çıkıyor; model
değişmedikçe sonuçlar değişmez (rastgelelik yok). Demoda yalnızca bu profiller kullanılmalı; sürpriz olmaz.

Gerekçe türleri:
- **davranış:** "Bu iki filmi birlikte puanlayan binlerce kişi var ve benzer puan vermişler."
- **içerik:** "Tag Genome etiketleri benziyor." Yeni filmlerde (2020–2026) hep bu türdür, çünkü yeni filmlerin
  MovieLens puanı yoktur.

---

## Profil 1: Animasyon sever (önerilen açılış)

**Beğendikleri (5 puan):** Oyuncak Hikayesi (1995), Kayıp Balık Nemo (2003), Ratatuy (2007), Yukarı Bak (2009)

**Sana özel:**

| # | Film | Çünkü | Tür |
|---|---|---|---|
| 1 | Sevimli Canavarlar (2001) | Kayıp Balık Nemo | davranış, 24.669 ortak izleyici |
| 2 | İnanılmaz Aile (2004) | Kayıp Balık Nemo | davranış, 22.129 |
| 3 | VOL-İ (2008) | Yukarı Bak | davranış, 17.688 |
| 4 | Oyuncak Hikayesi 3 (2010) | Yukarı Bak | davranış, 10.924 |
| 5 | Oyuncak Hikayesi 2 (1999) | Oyuncak Hikayesi | davranış, 21.410 |
| 6 | Şrek (2001) | Kayıp Balık Nemo | davranış, 25.918 |

**Yeni çıkanlar 2020–2026:**

| # | Film | Çünkü | Ortak etiketler |
|---|---|---|---|
| 1 | Soul (2020) | Yukarı Bak | animation, storytelling |
| 2 | Oyuncak Hikayesi 5 (2026) | Oyuncak Hikayesi | animation, cartoon, computer animation |
| 3 | Küçük Muzır Mektuplar (2024) | Kayıp Balık Nemo | — (zayıf bir öneri, aşağıya bakın) |
| 4 | Ailem Robotlara Karşı (2021) | Kayıp Balık Nemo | — |
| 5 | Ters Yüz 2 (2024) | Kayıp Balık Nemo | animation, children, computer animation |

**Canlı değişim anı:** Şrek'in kartında **"Beğenmedim"** düğmesine basın. Liste anında yenilenir: Şrek
çıkar, **Ters Yüz** girer. Yeni sıralama: VOL-İ, Oyuncak Hikayesi 3, Ters Yüz, İnanılmaz Aile, Oyuncak
Hikayesi 2, Sevimli Canavarlar. Söylenecek cümle: "Model her tıklamada yeniden hesaplıyor; 10 milisaniyeden kısa sürüyor."

## Profil 2: Bilimkurgu ve aksiyon klasikleri

**Beğendikleri:** Matrix (1999), Yıldız Savaşları: Yeni Umut (1977), Terminatör 2 (1991), Yaratığın Dönüşü
(1986), Jurassic Park (1993)

**Sana özel:**

| # | Film | Çünkü | Tür |
|---|---|---|---|
| 1 | Yıldız Savaşları: İmparator'un Dönüşü (1980) | Yeni Umut | davranış, 50.375 |
| 2 | Yıldız Savaşları: Jedi'nin Dönüşü (1983) | Yeni Umut | davranış, 47.538 |
| 3 | Yaratık (1979) | Yaratığın Dönüşü | davranış, 25.815 |
| 4 | Terminatör (1984) | Terminatör 2 | davranış, 31.673 |
| 5 | Indiana Jones: Kutsal Hazine Avcıları (1981) | Yeni Umut | davranış, 42.541 |
| 6 | Zor Ölüm (1988) | Terminatör 2 | davranış, 27.143 |

**Yeni çıkanlar:** Bol Şans, İyi Eğlenceler, Ölme! (2026), Çöl Avcıları (2024), **Dune: Çöl Gezegeni - Bölüm İki
(2024)**, Matrix Resurrections (2021), Sessiz Bir Yer 2 (2021)

Söylenecek cümle: "Dune 2 ve Matrix Resurrections'ın hiç MovieLens puanı yok. Model onları yalnızca TMDB'deki
açıklamalarından tahmin ettiği etiketlerle buldu."

## Profil 3: Korku ve gerilim

**Beğendikleri:** Cinnet (1980), Yaratık (1979), Kapan (Get Out, 2017), Korku Seansı (2013)

**Sana özel:** Yaratığın Dönüşü, Bıçak Sırtı, Sapık (Psycho), Full Metal Jacket, Kıyamet (Apocalypse Now),
Guguk Kuşu

> Burada dikkat çekici bir şey var: Cinnet'i sevenlere başka Kubrick filmleri (Full Metal Jacket) ve
> "başyapıt" etiketli klasikler öneriliyor. Bunun nedeni davranış benzerliği: aynı kişiler bu filmleri birlikte
> izlemiş. Bu, KNN'nin türü değil **izleyici kitlesini** yakaladığını gösteren iyi bir örnek.

**Yeni çıkanlar:** Cevher (The Substance, 2024), Antebellum (2020), Korku Seansı 3 (2021), Sessiz Bir Yer 2
(2021), Korku Seansı 4: Son Ayin (2025), Kurtuluş (2024). Bu raf çok tutarlı ve demo için en güvenli raf.

---

## Film detay sayfası örnekleri

**Kara Şövalye (2008), benzer filmler (hepsi davranış):** Batman Başlıyor, Kara Şövalye Yükseliyor, Başlangıç,
Prestij, Köstebek, Dövüş Kulübü. Söylenecek cümle: "Kara Şövalye ile Başlangıç'ı 28.269 kişi birlikte puanlamış."

**Dune: Çöl Gezegeni - Bölüm İki (2024), yeni film:** Benzerleri Dune (2021), Uzay Çöpçüleri, Star Wars:
Mandalorian ve Grogu, Avatar: Suyun Yolu. Hepsi içerik benzerliği; ortak izleyici sayısı 0.

## Kaçınılacaklar (bilinen zayıflıklar)

- **"Matrix + Başlangıç + Yıldızlararası" profili:** Yeni film rafında **Tufan (The Great Flood, 2025)** ilk sırada
  çıkıyor. Ortak etiketi yalnızca "visually appealing". Demoda kullanmayın. Soru gelirse dürüstçe anlatın
  (`soru_cevap.md`, soru 12).
- Yeni film rafında bazen etiketi zayıf eşleşen filmler çıkabiliyor (ör. Küçük Muzır Mektuplar). Nedeni:
  bu filmlerin etiketleri tahmini.
- Yeni filmlerin "benzer filmleri" çoğunlukla yine yeni filmler oluyor. Tahmini etiketler birbirine
  benzediği için bu beklenen bir durum.
