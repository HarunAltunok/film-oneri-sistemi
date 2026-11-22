# Animasyon video senaryosu (~90 saniye)

**Amaç:** Projeyi kod bilmeyen birine 90 saniyede anlatmak. Sunumun başında ya da sitenin giriş sayfasında
oynatılabilir.
**Ton:** Sade, merak uyandıran; koyu zemin üzerine tek bir vurgu rengi (sitenin rengiyle aynı).
**Sayılar:** Yalnızca `sayilar.md` dosyasından. Videoda geçen her sayı aşağıda yazılı; başka sayı eklemeyin.
**Araç önerisi:** Canva, CapCut, After Effects, Keynote ya da PowerPoint'in "Morph" geçişi yeterli. Seslendirme
ekipten biri tarafından yapılabilir.

---

| # | Süre | Görüntü | Ekrandaki yazı | Seslendirme |
|---|---|---|---|---|
| 1 | 0:00–0:07 | Karanlık ekranda sonsuza uzanan film afişi ızgarası; kamera geri çekiliyor. | **14.529 film** | "Akşam oldu, bir film izlemek istiyorsun. Ama seçenek çok." |
| 2 | 0:07–0:14 | İmleç afişler arasında kararsızca gezinir; saat ilerler. | "Ne izlesem?" | "Seçmek, izlemekten uzun sürüyor." |
| 3 | 0:14–0:24 | Ekrana minik yıldızlar yağar ve bir veri bulutu oluşur. | **25.000.000 puan** · 162.000 kişi | "Biz bu soruyu 25 milyon gerçek puana sorduk. 162 bin kişinin 25 yılda verdiği puanlara." |
| 4 | 0:24–0:36 | İki afiş: Kara Şövalye ve Başlangıç. Aralarında küçük insan figürleri belirir ve iki filme birden yıldız verir. Afişler arasında bir çizgi kalınlaşır. | **28.269 kişi ikisini de izledi** | "İki filmi aynı kişiler sevmişse, bu filmler birbirine benzer. Buna benzerlik analizi diyoruz." |
| 5 | 0:36–0:46 | Kara Şövalye'nin etrafında yörüngede dönen 50 küçük afiş; en yakın 5'i parlıyor. | **K = 50 en yakın komşu** | "Her film için en yakın 50 komşuyu bulduk. Algoritmanın adı da buradan geliyor: K-en yakın komşu." |
| 6 | 0:46–0:56 | Kullanıcı 3 filme kalp verir; bu filmlerin komşu bağları ışıldar ve en çok ışık alan 10 film öne çıkar. | "Sevdiklerine en yakın 10 film" | "Sen birkaç film seçiyorsun; sistem bunlara en yakın filmleri topluyor ve sıralıyor." |
| 7 | 0:56–1:06 | Hiç bağı olmayan yeni bir afiş (ör. Dune: Bölüm İki) belirir. Üzerinden etiketler uçuşur ("bilimkurgu", "çöl", "destansı") ve bu etiketler ona yeni bağlar örer. | **2020–2026: 1.357 yeni film** | "Peki hiç puanı olmayan yeni filmler? Onları içeriklerinden tanıyoruz: konusundan, türünden, ekibinden." |
| 8 | 1:06–1:16 | Basit bir çubuk grafik: "Popüler olanı öner" kısa bir çubuk, "Bizim KNN" uzun bir çubuk. Üzerinde "+%70" yazar. | **%70 daha iyi** | "Gerçek verilerle test ettik: herkese en popüler filmleri önermekten yüzde 70 daha iyi." |
| 9 | 1:16–1:24 | Bir öneri kartı açılır: "Sevimli Canavarlar · Çünkü Kayıp Balık Nemo'yu beğendin". | "Her önerinin bir nedeni var" | "Ve her öneri, nedenini söylüyor." |
| 10 | 1:24–1:30 | Logo, proje adı, "EBLG463 · Grup 9" ve dört isim. | Proje adı · Grup 9 | "Ne izleyeceğini sevdiğin filmler söylesin." |

---

## Videoda kullanılan sayıların kaynağı

| Sayı | `sayilar.md` dosyasındaki yeri |
|---|---|
| 14.529 film | 1. Veri › TMDB › Toplam katalog |
| 25.000.000 puan, 162.000 kişi | 1. Veri (25.000.095 puan, 162.541 kullanıcı) |
| "25 yılda" | 1. Veri › Tarih aralığı: 1995–2019 (puanlar 1995–2019 arasında verildi; filmler daha eski olabilir) |
| 28.269 kişi | `demo_senaryolari.md` › Kara Şövalye ↔ Başlangıç |
| K = 50 | 2. Model › Komşu sayısı |
| 1.357 yeni film | 1. Veri › Yeni filmler |
| %70 | 3. Sonuçlar › Item-KNN − Popülerlik |

## Görseller

- Afişler: TMDB (`ekip/web_veri/filmler.json` dosyasındaki `afis` alanı). Video herkese açık paylaşılacaksa
  telif açısından afiş yerine soyut film karesi çizimleri kullanmak daha güvenli.
- Videonun sonunda TMDB atfı: "This product uses the TMDB API but is not endorsed or certified by TMDB."
- Müzik: telifsiz bir kütüphaneden (ör. YouTube Ses Kitaplığı).
