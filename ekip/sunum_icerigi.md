# Sunum içeriği (8–10 dakika + 3 dakika soru)

Bu metin, web sitesindeki **sunum modu** slaytlarının içeriğidir. Her slaytta şunlar var:
**Ekranda** (slaytta görünecek az sayıda kelime), **Görsel**, **Konuşmacı notu** (söylenecekler) ve **süre**.
Sayıların hepsi `sayilar.md` dosyasından alındı.

Önerilen konuşmacı dağılımı: her görev sahibi kendi bölümünü anlatır, böylece herkes söz alır.

| Bölüm | Slaytlar | Kim | Süre |
|---|---|---|---|
| Açılış ve veri | 1–4 | Görev 1 (Harun) | ~2:40 |
| Algoritma | 5–8 | Görev 2 | ~3:30 |
| Yeni filmler ve sinir ağı | 9–10 | Görev 4 / Ahmet | ~1:30 |
| Canlı demo ve kapanış | 11–12 | Görev 3 | ~2:15 |
| **Toplam** | | | **~9:55** |

Süre aşılırsa önce slayt 10 (sinir ağı) kısaltılır.

---

### Slayt 1: Kapak (0:20)

**Ekranda:** "Ne izlesem?" (büyük) · "KNN ile film öneri sistemi" · EBLG463 · Grup 9 · dört isim
**Görsel:** Koyu zemin, arkada afiş kolajı.
**Konuşmacı notu:** "Merhaba, biz 9. grubuz. Projemiz: K-en yakın komşu ve benzerlik analiziyle çalışan bir film
öneri sistemi. 25 milyon gerçek puandan öğreniyor ve 2026'ya kadarki filmleri kapsıyor."

### Slayt 2: Problem (0:40)

**Ekranda:** "14.529 film. Hangisi senin için?"
**Görsel:** Sonsuz bir afiş ızgarası; içinden 10 tanesi parlıyor.
**Konuşmacı notu:** "Katalog büyüdükçe seçmek zorlaşıyor. Amacımız, kullanıcının beğendiği birkaç filmden yola
çıkıp ona en uygun 10 filmi sıralamak. Bunu yaparken 'neden bu filmi önerdin?' sorusunu da cevaplayabilmek
istedik."

### Slayt 3: Veri (0:50)

**Ekranda:**
- MovieLens 25M: **25 milyon puan**, 162 bin kullanıcı, 1995–2019
- Tag Genome: her film için **1.128 içerik etiketi**
- TMDB: Türkçe başlık ve özet, afiş, fragman
- **+1.357 yeni film** (2020–2026, 500'den fazla oy)

**Görsel:** `reports/explore/uzun_kuyruk.png` (film başına puan sayısı: az sayıda film çok puan alıyor).
**Konuşmacı notu:** "Ana verimiz GroupLens'in MovieLens 25M veri seti: gerçek kullanıcıların verdiği 25 milyon
puan. Tag Genome her filmi 1.128 etiketle tanımlıyor; 'karanlık', 'zekice kurgu', 'Pixar' gibi. Veri 2019'da
bittiği için TMDB'den Türkçe bilgileri, afişleri ve 2020–2026 arası 1.357 yeni filmi ekledik. Toplam katalog
14.529 film."

### Slayt 4: Veri hazırlama (0:50)

**Ekranda:**
- Film ≥ 50 puan, kullanıcı ≥ 20 puan → filmlerin %78'i gitti, puanların yalnızca **%1,4'ü**
- Zamana göre bölme: eski %72 → eğitim · %8 → ayar · en yeni %20 → test
- Zaman sızıntısı: **0 kullanıcı**

**Görsel:** Bir kullanıcının puanlarının zaman çizgisi; üç renkle bölünmüş (eğitim | doğrulama | test).
**Konuşmacı notu:** "5 kişinin puanladığı bir filmin benzerliği tesadüftür; bu yüzden 50'den az puan alan filmleri
çıkardık. Filmlerin çoğu gitti ama puanların neredeyse hepsi kaldı. Test için her kullanıcının **en yeni**
puanlarını ayırdık. Model geçmişe bakıp geleceği tahmin ediyor; rastgele bölseydik geleceği görmüş olurdu.
Bunu her kullanıcı için kontrol ettik: sızıntı yok."

### Slayt 5: Benzerlik (1:00)

**Ekranda:** "Kara Şövalye ↔ Başlangıç: **28.269** kişi ikisini de puanlamış → benzerlik 0,33"
**Görsel:** İki film afişi; aralarında ortak izleyicileri temsil eden noktalar.
**Konuşmacı notu:** "İki film ne kadar benzer? Her filmi, onu puanlayan kişilerin puanlarından oluşan bir vektör
olarak düşünüyoruz ve iki vektörün kosinüs benzerliğine bakıyoruz. Önce her kullanıcının kendi ortalamasını
çıkarıyoruz (adjusted kosinüs), çünkü kimisi her filme 4 verir, kimisi 2. Böylece 'bu kişi bu filmi
**kendi ortalamasına göre** sevdi mi?' sorusunu karşılaştırmış oluyoruz."

### Slayt 6: KNN ile öneri (0:45)

**Ekranda:**
```
skor(film) = Σ  benzerlik(film, komşu) × (puanın − ortalaman)
           50 en yakın komşu
```
**Görsel:** Bir film ve onu saran 50 komşu; kullanıcının beğendikleri yeşil, beğenmedikleri kırmızı.
**Konuşmacı notu:** "Her filmin en benzer 50 komşusunu saklıyoruz; KNN'nin K'si bu. Bir filmin skoru, o filmin
komşularından kullanıcının puanladıklarına bakılarak hesaplanıyor. Ortalamanın üstünde puanladığın bir komşu
filmi yukarı iter, altında puanladığın aşağı çeker. Eski puanların ağırlığı da zamanla azalıyor (τ = 365 gün);
zevkler değişiyor. Bu ağırlık denediğimiz her ayarda sonucu %2,5–3,9 iyileştirdi."

### Slayt 7: Hibrit: içeriğe doğru büzülme (1:00)

**Ekranda:**
```
w = n / (n + 100)            n: ortak izleyici sayısı
benzerlik = w · davranış + (1 − w) · γ · içerik
```
"Kanıt çoksa davranış, kanıt azsa içerik."
**Görsel:** Bir kaydırıcı: n = 0'da tamamen "içerik", n = 10.000'de tamamen "davranış".
**Konuşmacı notu:** "Klasik yöntemde ortak izleyicisi az olan film çiftlerinin benzerliği sıfıra çekilir. Biz
sıfıra değil, Tag Genome etiketlerinin benzerliğine çekiyoruz. Hiç puanı olmayan yeni bir filmde n sıfır olur ve
benzerlik tamamen içerikten gelir. KNN'yi yeni filmlere bu sayede genişletebildik."

### Slayt 8: Sonuçlar (0:45)

**Ekranda:**

| | NDCG@10 |
|---|---|
| Popülerlik | 0,073 |
| **KNN (bizim)** | **0,124** |

"**%70** daha iyi, istatistiksel olarak anlamlı" · "Her 2 kullanıcıdan 1'inde ilk 10'da beğeneceği film var"
**Görsel:** `reports/evaluate/karsilastirma.png`
**Konuşmacı notu:** "Ölçütümüz NDCG@10: kullanıcının gerçekten beğendiği filmler ilk 10 öneride kaç tane ve ne
kadar üstte. 10.000 test kullanıcısında herkese en popüler filmleri öneren yöntemi %70 geçiyoruz. Bootstrap
testi bu farkın tesadüf olmadığını gösteriyor. Ayarları (k, λ, γ, τ) 72 deneme ile yalnızca doğrulama
verisinde seçtik; teste bir kez baktık."

### Slayt 9: 2026'ya güncel: yeni filmler (1:00)

**Ekranda:**

| Hiç puanı olmayan filmlerde | Raf NDCG@10 |
|---|---|
| Klasik KNN | 0,008 |
| **Bizim hibrit (TMDB metninden etiket tahmini)** | **0,070** |

**Görsel:** Dune: Bölüm İki afişi; altında tahmin edilen etiketler ("sci fi", "great ending", ...).
**Konuşmacı notu:** "Klasik KNN, puanı olmayan bir filmi hiç tanıyamaz. Bunu test etmek için 658 filmi eğitimden
tamamen sakladık: klasik KNN 0,008'de kaldı. 2020 sonrası filmlerin Tag Genome'u da yok; onları TMDB'deki
konu, anahtar kelime ve ekip bilgisinden **tahmin ettik**. Tahmini etiketlerle 0,070'e çıkıyoruz. Gerçek
etiketlerle bu sayı 0,112 olurdu; yani tahminle onun yaklaşık üçte ikisine ulaşıyoruz."

### Slayt 10: Bir adım ötesi: sinir ağı (0:30)

**Ekranda:**

| | Test NDCG@10 |
|---|---|
| KNN | 0,124 |
| SASRec (Transformer sinir ağı) | 0,152 (+%23) |

*Dipnot (küçük yazı): Meta'nın 2024 modeli HSTU da aynı sonucu verdi (0,155).*

**Konuşmacı notu:** "Merak ettik: modern sinir ağları ne kadar ileri gidebilir? Transformer tabanlı bir sinir
ağını aynı veri ve aynı kurallarla eğittik. Sinir ağı yaklaşık %23 daha iyi sıralıyor ve fark istatistiksel olarak
anlamlı. Ama KNN önerisini açıklayabiliyor ('Up'ı sevdiğin için'), yeni filmlere genişleyebiliyor ve ekran kartı
olmadan anında hesaplanıyor. Sinir ağının eğitimi ekran kartında saatler sürdü. Ürün için KNN'yi seçtik."

### Slayt 11: Canlı demo (2:00)

**Ekranda:** "Canlı demo" düğmesi → giriş sayfası.
**Akış (`demo_senaryolari.md`):**
1. "Animasyon sever" profiliyle giriş. "Sana özel" rafı: Sevimli Canavarlar, İnanılmaz Aile, VOL-İ.
2. Bir kartın gerekçesini göster: "Çünkü Kayıp Balık Nemo · 24.669 ortak izleyici".
3. "Yeni çıkanlar" rafı: Soul, Oyuncak Hikayesi 5, Ters Yüz 2. "Bunların hiç puanı yok."
4. Şrek'te "Beğenmedim" → liste anında değişir, Ters Yüz girer.
5. (Zaman kalırsa) Kara Şövalye'nin detay sayfası: fragman ve benzer filmler.

### Slayt 12: Kapanış (0:15)

**Ekranda:** "Ne izlesem? → Ne sevdiğini söyle." · Teşekkürler · Sorular?
**Küçük not (slaytın altında):** Sınırlılıklar: çevrimdışı test, 2019'da biten puanlar, popülerlik yanlılığı.
**Konuşmacı notu:** "Sınırlılıklarımızın farkındayız: test geçmiş puanlarla yapıldı ve öneriler popüler filmlere
yatkın. Dinlediğiniz için teşekkürler, sorularınızı alalım."

---

## Vurucu anlar (projeyi öğrenirken çıkan en güçlü örnekler)

Bunlar slaytlara **eklenebilecek** somut örnekler; hepsi gerçek veriden/modelden. Ayrıntı: `egitim/21_kilit_sorular.md`.
Sayılar `sayilar.md` bölüm 7'de.

| Slayt | Vurucu an | Ekranda / söylenecek |
|---|---|---|
| 3–4 | **"Filmlerin çoğunu attık, verinin neredeyse hiçbirini kaybetmedik."** | Filmlerin %78'i gitti, puanların %1,4'ü. Görsel: "Filmler kaç puan almış?" çubuk grafiği (35 bin film 10'dan az puan almış). |
| 4 | **"Veri temizdi; biz filtreledik ve dönüştürdük."** | Tekrarlanan puan 0, aralık dışı puan 0. (Hoca "veriyi nasıl temizlediniz?" derse doğru terim.) |
| 4 | **Final sınavı benzetmesi** | Eğitim = ders kitabı, doğrulama = deneme sınavı, test = final. "Final sorularını önceden görmemek için en yeni puanları sakladık." |
| 5 | **Not çizelgesi** | Uzun tablo → 162.242 × 13.172'lik çizelge (2,1 milyar hücre, yalnızca %1,15'i dolu). Görsel: 4 kullanıcı × 4 film küçük tablo, boş hücreler gri. "groupby değil pivot: kimin ne verdiğini korumamız gerek." |
| 5 | **Ham kosinüs yanılıyor** | 4 kişilik örnekte Toy Story–Testere: ham kosinüs **+0,82** ("çok benzer"), adjusted **−0,89** (zıt). "Cimri" Mehmet'in 2-2-1 puanları ortalaması çıkınca Ayşe'nin 5-5-2'siyle aynı desen. |
| 5 | **Model türleri bilmiyor ama buluyor** | Toy Story'nin komşuları: Oyuncak Hikayesi 2, Sevimli Canavarlar, Nemo… ve Geleceğe Dönüş, Indiana Jones, Yıldız Savaşları. Tür etiketi yok, sadece "kim neyi sevdi". |
| 6 | **Oy benzetmesi + açıklama** | Toy Story 5, Up 5, Saw 1 veren kullanıcı → 1. Oyuncak Hikayesi 2, 3. VOL-İ ("Up'ı sevdiğin için"), en dipte Testere serisi (sevmediğin film komşularına negatif oy verir). |
| 6 | **"Puan tahmini değil sıralama"** | Paydalı ders kitabı formülü sıralamayı yarıya düşürdü; site yıldız değil 10 film gösteriyor. |
| 7 | **9 kişiye güvenilmez** | Wings of Courage ↔ Across the Sea of Time: davranış benzerliği 0,198 ama 9 ortak izleyiciden. Hibrit: 0,026. Dune: Bölüm İki hiç puanı olmadan Dune'un komşusu. |
| 9 | **(Planlanan) Kendi hatamızı bulduk ve düzelttik** | Yeni filmlerin komşularının %54'ü yeni film (beklenen %9); Ters Yüz 2 → Ters Yüz yalnızca 49. sırada. Sebep, çözüm ve önce/sonra rakamları 6. adımda eklenecek. Hikâye: *bulduk → ölçtük → anladık → çözdük → ölçtük.* |
| Soru-cevap | **DVC'nin gerçek kurtarışı** | Bir parquet dosyası metin düzenleyicide kaydedilip bozuldu (28 KB → 40 KB); DVC fark etti ve 1 saniyede geri getirdi. |

## Hazır grafikler (`reports/`)

| Dosya | Ne gösteriyor | Hangi slayt |
|---|---|---|
| `reports/explore/uzun_kuyruk.png` | Film başına puan sayısı (uzun kuyruk) | 3 |
| `reports/explore/puan_yillara_gore.png` | Puanların yıllara dağılımı | 3 (yedek) |
| `reports/explore/puan_dagilimi.png` | Yıldız dağılımı | yedek |
| `reports/train/izgara.png` | 72 ayar denemesi | 8 (yedek) |
| `reports/evaluate/karsilastirma.png` | Model karşılaştırması | 8 |
