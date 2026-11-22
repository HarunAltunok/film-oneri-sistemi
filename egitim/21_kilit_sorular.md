# 21 · Kilit sorular: projeyi öğrenirken sorulanlar

## Hedef

Bu bölüm, projeyi öğrenirken **gerçekten sorulan** soruları ve cevaplarını topluyor (Harun ile Claude Code
oturumu, 18–20 Kasım 2026). Bu soruların çoğu, sunumda hocanın ya da sınıfın soracağı sorularla aynı. Her
cevapta önce **kısa cevap**, sonra **benzetme**, sonra **gerçek rakam** ve **kodda nerede olduğu** var.

Sunumda kullanılacak hâlleri `ekip/sunum_icerigi.md` ("Vurucu anlar") ve `ekip/soru_cevap.md` ("E" bölümü)
dosyalarında. Sayıların tek kaynağı `ekip/sayilar.md` (bölüm 7).

---

## A. Veri

### 1. "Veriyi temizledik mi?"
**Kısa cevap:** Temizlemeye gerek kalmadı; **filtreledik ve dönüştürdük.**

| Yapılan | Anlamı | Bizde |
|---|---|---|
| Temizleme | Hatalı veriyi düzeltmek/silmek | Gerek yok: tekrarlanan puan **0**, aralık dışı puan **0** (explore kontrol etti) |
| Filtreleme | Doğru ama işe yaramayan veriyi çıkarmak | < 50 puanlı filmler, < 20 film puanlamış kullanıcılar |
| Dönüştürme | Modelin kullanacağı biçime sokmak | Kimlikleri 0'dan numaralamak, eskiden yeniye sıralamak, parquet |

Sunum cümlesi: *"MovieLens temiz bir veri seti; biz onu filtreledik ve dönüştürdük."*

### 2. "45 bin filmi atınca niş filmler hiç önerilmiyor mu?"
**Evet, bu bilinçli bir takas ve bir kısıt.** 50'den az puanlı bir film katalogda yok, önerilemez. Ama:
- Atılan filmler puanların yalnızca **%1,4**'ünü taşıyor (filmlerin %78'i, puanların %1,4'ü).
- 12 kişinin puanından çıkan "benzerlik" tesadüftür; o filmi önermek kaliteyi düşürürdü.
- 50–99 puanlı **2.850** az bilinen film hâlâ katalogda.
- Puanı **hiç olmayan** filmleri önermenin yolunu kurduk (yeni filmler, Bölüm 15). Aynı yöntem eski niş
  filmlere de uygulanabilir.

### 3. "1000+ puanlı filmler aykırı değer (outlier) değil mi?"
**Hayır.** Aykırı değer **hatalı/anormal ölçüm** demek (7 yıldızlık puan, 1850 tarihli zaman damgası). 81 bin
kişinin puanladığı Pulp Fiction hatalı değil, **gerçekten popüler.** Asıl risk **popülerlik yanlılığı**; onu
popülerlik taban çizgisiyle (0,073) ve adjusted kosinüsle kontrol ediyoruz. Aykırıya benzeyen taraf
kullanıcılarda: bir kullanıcı **32.202** puan vermiş; buna özel işlem yapmıyoruz (bilinen kısıt).

### 4. "Kullanıcıların en az 20 film puanlamış olmasına neden gerek var?"
1. **Zevki öğrenmek için:** 3 filmlik geçmişten zevk anlaşılmaz.
2. **Test için:** En yeni %20 test. 20 puanlı kullanıcıda 4 test filmi kalır; 5 puanlıda 1.

MovieLens zaten "en az 20 puan" kuralıyla yayımlıyor; filmler silinince **299** kullanıcı 20'nin altına düştü ve
filtre onları attı (162.541 → 162.242). Bu kural yeni bir şey eklemiyor, MovieLens'in kuralını koruyor.

### 5. "Yılı olmayan filmlere ne yaptık?" ve "puan yılı ile film yılı aynı şey mi?"
İki **farklı** yıl var: **film yılı** (Toy Story **1995**, başlıktan) ve **puan yılı** (biri 2016'da puanlamış,
zaman damgasından). Bölme ve "yıllara göre puan" grafiği **puan yılını** kullanır. Film yılı modelde kullanılmıyor,
yalnızca gösteriliyor. Filtreden sonra 18 filmin başlığında yıl yoktu; birleştirmede 12'si TMDB'den dolduruldu.

### 6. "Ham MovieLens nasıldı? Neden her yerde numaralar var?"
MovieLens **normalize** (ilişkisel) bir veri seti: puanlar (`ratings.csv`: userId, movieId, puan, zaman) ve filmler
(`movies.csv`: movieId, ad, tür) **ayrı tablolarda**, `movieId` ile bağlı. Her bilgi tek yerde durur (Pulp
Fiction'ın adı 79 bin kez tekrar yazılmaz). "Pulp Fiction'a kaç kişi puan verdi?" cevabı hiçbir dosyada hazır
değil; `JOIN` + `GROUP BY` ile hesaplanır. DBeaver'daki `okunur` şeması bu birleştirmeleri hazır yapar.

---

## B. Veriden matrise (en önemli kısım)

### 7. "Farklı kişilerin aynı filme verdiği puanları nasıl grupladık? groupby mı?"
**groupby yapmadık; tabloyu bir matrise "döndürdük" (pivot).**

**Benzetme: not çizelgesi.** Satırlar öğrenciler, sütunlar sınavlar, hücreler notlar; sınava girmeyenin hücresi boş.
Bizde satırlar **kullanıcılar**, sütunlar **filmler**, hücreler **puanlar**.

Gerçek veriden bir parça (gerçek kullanıcılar, 4 film):

| user | Pulp Fiction | The Matrix | Toy Story | Toy Story 2 |
|---|---|---|---|---|
| 1 | · | 5,0 | 3,5 | 4,5 |
| 2 | 5,0 | 4,0 | 4,0 | · |
| 3 | 4,0 | 4,5 | 3,0 | 3,0 |
| 4 | 4,0 | · | 4,0 | · |

Uzun tablodaki her satır ("user 1, Toy Story 2, 4,5") matriste bir hücreye yerleşir. Aynı filmin puanları kendiliğinden
**aynı sütuna** düşer. Kod tek satır ([data_io.py:44](../src/filmrec/models/data_io.py)):
```python
R = sp.csr_matrix((puan, (user, item)), shape=(162242, 13172))   # değer, (satır, sütun)
```

**Neden groupby değil?** `groupby("film")` her filmi **tek sayıya** indirir (bu örnekte Toy Story ortalaması 3,67) ve
**kimin** verdiğini kaybeder. Benzerlik için tam o bilgi gerekir: "Toy Story'yi seven **1. kullanıcı** Toy Story 2'yi
de sevmiş mi?" Matris puanları **kullanıcıya göre hizalar**; iki filmi karşılaştırmak, iki sütunu satır satır
eşleştirmektir.

DBeaver'da görmek için (SQL karşılığı `PIVOT`):
```sql
PIVOT (SELECT kullanici, film, puan FROM okunur.puanlar
       WHERE film IN ('Toy Story','Toy Story 2','Pulp Fiction','The Matrix') AND kullanici IN (1,2,3,4,7,9))
ON film USING first(puan) ORDER BY kullanici;
```

### 8. "Matris nasıl 162 bin × 13 bin oluyor? Bazı filmleri 10 bin kişi puanlamış ama..."
Matrisin boyutu **puan sayısına değil, kişi ve film sayısına** göre: 162.242 kullanıcı → 162.242 satır, 13.172 film
→ 13.172 sütun = **2,1 milyar hücre**. Bunların yalnızca **24,6 milyonu (%1,15) dolu.**

| Film | Sütun uzunluğu | Dolu hücre | Doluluk |
|---|---|---|---|
| Pulp Fiction | 162.242 | 79.649 | %49 |
| Toy Story | 162.242 | 57.293 | %35 |
| En az puanlı film | 162.242 | 50 | %0,03 |

Her sütun aynı uzunlukta (sınıf listesi kadar); fark kaç hücrenin dolu olduğunda. `csr_matrix` (**SciPy**, "seyrek
matris") yalnızca dolu hücreleri saklar: yoğun hâli ~8,5 GB olurdu, seyrek hâli ~200 MB.

### 9. "Ana veri setimiz bu matris mi?"
**Aynı veri, iki şekil.** Diskte **uzun tablo** (24,6 milyon satır × 3 sütun, parquet); bellekte, yalnızca model
çalışırken **matris** (162 bin × 13 bin). Yeni bilgi eklenmez, düzen değişir.

### 10. "Matrise ana veri setinin tamamını mı çeviriyoruz?"
Her aşama **kendi işine uygun parçayı** çevirir; bölmenin (split) anlamı burada ortaya çıkar:

| Aşama | Matrise giren | Neden |
|---|---|---|
| train (ayar seçimi) | fit (%72) | Ayarları val'de denemek için val'i görmemeli |
| evaluate (final sınavı) | fit + val (%80) | Test'te ölçmek için test'i görmemeli |
| export (web sitesi) | hepsi (%100) | Ölçüm bitti; gerçek kullanımda bütün veri kullanılır |

### 11. "Madem matrise çeviriyoruz, o kadar parquet işlemini neden yaptık?"
**Benzetme: parquet buzdolabı, matris tencere.** Yemek tencerede pişer ama malzeme buzdolabında saklanır.
1. Pipeline ayrı programlardan oluşuyor; bir program bitince belleği silinir. Aşamalar arası taşıyıcı parquet.
2. Filtre, bölme, birleştirme tabloda kolay, matriste zor (matriste zaman sırası ve film adı yok).
3. Her aşama farklı bir matris istiyor; uzun tablodan saniyeler içinde kurulur.
4. Matris bilgi kaybettirir (tarih, ad, asıl kimlik).
5. İnsan (DBeaver) parquet okuyabilir, matris dosyası okuyamaz.

Neden CSV değil? Aynı puanlar CSV olarak **~650 MB**, parquet olarak **~150 MB**; parquet sayıyı sayı olarak saklar,
çok hızlı okunur, tipleri korur, tek sütun okunabilir. "Parquet" Fransızca "parke" demek: veri sütun sütun dizilir.

---

## C. Yöntem

### 12. "Bu dosyada yapılan işin adı ne? İleri seviye mi?"
**Öğe tabanlı işbirlikçi filtreleme** (*item-based collaborative filtering*) için **film-film benzerlik matrisi.**
Amazon'un "bu ürünü alanlar şunları da aldı" özelliği. Fikir basit: *aynı kişilerin benzer şekilde beğendiği iki
film benzerdir.* Kodu karmaşık gösteren şey yöntem değil **boyut**: 87 milyon film çiftini döngüyle hesaplamak
saatler sürerdi; seyrek matris + matris çarpımı hepsini birden hesaplar. Sunumda matris hilesini anlatmak gerekmez.

### 13. "Burada yaptığımız iş feature engineering mi?"
**Kısmen ön işleme, asıl kısmı modelin eğitimi.** KNN **bellek tabanlı** (lazy) bir yöntem: ağırlık öğrenmez.
- Kullanıcı ortalamasını çıkarmak → **ön işleme / normalizasyon**
- Film-film benzerlik tablosu + en yakın 50 komşu → **modelin eğitimi** (modelin kendisi bu tablo)
- Gerçek feature engineering: Tag Genome vektörleri ve yeni filmler için TF-IDF (Bölüm 15)

Sunum cümlesi: *"KNN'de klasik anlamda eğitim yok; eğitim, filmler arası benzerlik tablosunu hesaplamaktan ibaret."*

### 14. "Neden ham kosinüs değil de adjusted kosinüs?" (en güçlü örnek)
4 kişi, 3 film (gerçek kodla hesaplandı, `user_means` + `center_rows` + `_gram_dense`):

| | Toy Story | Toy Story 2 | Testere |
|---|---|---|---|
| Ayşe | 5 | 5 | 2 |
| Mehmet (cimri) | 2 | 2 | 1 |
| Can | 4 | – | 5 |
| Zeynep | – | 4 | 2 |

- **Ham kosinüs** Toy Story–Testere: **+0,82** ("çok benzer"!) çünkü bütün puanlar pozitif.
- **Adjusted** (her kişinin ortalamasını çıkar) Toy Story–Testere: **−0,89** (birini sevenler diğerini sevmemiş). ✓
- Mehmet'in ham puanları 2, 2, 1 (hepsi düşük); ortalaması çıkınca Ayşe'yle **aynı deseni** gösteriyor:
  animasyonları kendi ortalamasından çok, Testere'yi az sevmiş.

Projede ölçüldü: ham kosinüs **%12** daha kötü; seçenek koddan kaldırıldı.

### 15. "Toy Story'nin komşuları kim?" (CF'nin gücünü gösteren tablo)
Gerçek model (`model.neighbors`): Oyuncak Hikayesi 2 (0,367, 21.410 ortak izleyici), Sevimli Canavarlar, Oyuncak
Hikayesi 3, Kayıp Balık Nemo, Aslan Kral, Alaaddin, **Geleceğe Dönüş**, İnanılmaz Aile, **Indiana Jones**, **Yıldız
Savaşları**. Model türleri **bilmiyor**, yine de Pixar/Disney filmlerini buluyor; üstelik animasyon olmayan ama aynı
kitlenin sevdiği "aile klasikleri"ni de buluyor. Tür bilgisiyle çalışan bir sistem bunları bulamazdı.

### 16. "KNN skoru neyin formülü?"
KNN'in **tahmin** aşaması: `skor(u, i) = Σ_j s_ij × (r_uj − μ_u) × e^(−yaş/τ)`, j = i'nin **en yakın 50 komşusu**
arasından kullanıcının puanladıkları. **Benzetme: oy.** İzlediğin her film komşularına oy verir: ağırlık =
benzerlik, yön = sevdin mi (+) sevmedin mi (−), tazelik = ne kadar yakın zamanda.

Gerçek modelle örnek (Toy Story 5, Up 5, Saw 1; ortalama 3,58):
- **Oyuncak Hikayesi 2 +0,674** = Toy Story'den 0,37 × 1,42 + Up'tan 0,11 × 1,42
- **VOL-İ +0,651**: çoğunlukla **Up**'tan (0,33) → "Up'ı sevdiğin için" açıklaması
- Listenin dibinde **Testere serisi** (−0,31 … −0,42): sevmediğin film komşularına **negatif oy** verdi

### 17. "Neden paydada bölme yok?" / "Puan tahmini ile NDCG farkı ne?"
İki ayrı soru: **puan tahmini** ("kaç yıldız verir?", ölçüt RMSE) ve **sıralama** ("hangi 10 filmi gösterelim?",
ölçüt NDCG@10). Site 10 film gösteriyor, yıldız tahmini göstermiyor; biz **sıralama** yapıyoruz. Ders kitabı formülü
(ağırlıklı ortalama, paydalı) puan tahmini içindir; sıralamada tek bir zayıf komşusu olan nadir filmleri yukarı taşır,
projede sıralamayı **yarıya** düşürdü. Bu yüzden `predict` ve RMSE koddan kaldırıldı.

### 18. "τ (tazelik) gerekli mi?" (tartışılıp karar verildi)
Kaldırmayı tartıştık, **tuttuk**. Lehine: NDCG'yi **%2,8** artırıyor, "zevkler değişir" sezgisel. Aleyhine: formülü ve
kodu karmaşıklaştırıyor. Önemli gözlem: **web sitesindeki yeni kullanıcının zaman bilgisi yok, τ demoda devreye
girmiyor**; yalnızca ölçüm sonuçlarını etkiliyor. 1 yıl önceki puan e⁻¹ ≈ 0,37, 3 yıl önceki ≈ 0,05 ağırlık alır.

### 19. "Item-KNN ve User-KNN ne?"
Aynı fikir, iki yön. **Item-KNN:** "sevdiğin filmlere benzeyen filmler" (komşu = film). **User-KNN:** "sana benzeyen
kişilerin sevdikleri" (komşu = kullanıcı). Sonuç: 0,124 ve 0,126, fark anlamlı değil. Item-KNN'i seçtik çünkü komşular
**önceden hesaplanır** (hızlı) ve **açıklanabilir** ("Up'ı sevdiğin için").

### 20. "Hibrit ne işe yarıyor?" (iki gerçek örnek)
`s = w · davranış + (1 − w) · γ · içerik`, `w = n / (n + 100)`. **Kanıt çoksa davranış, kanıt azsa içerik.**
- **Wings of Courage → Across the Sea of Time:** davranış benzerliği 0,198 ama yalnızca **9** ortak izleyiciden
  (tesadüf). w = 0,083 → hibrit benzerlik **0,026**. Model: "9 kişiye güvenmem, içeriğe bakarım."
- **Dune: Bölüm İki → Dune (2021):** **hiç** puan yok (n = 0), benzerlik tamamen içerikten (0,031).

Klasik yöntem az kanıtta benzerliği **sıfıra** çeker; biz **içeriğe** çekiyoruz ("içeriğe doğru büzülme").
Bilinen filmlerde fark yok (0,124 = 0,124, çünkü orada w ≈ 1); **yeni filmlerde 0,008 → 0,112** (yaklaşık 14 kat).
İçerik benzerlikleri sayıca ~7 kat büyük (0,54'e karşı 0,08), bu yüzden **0,141** ile ölçeklenir.

---

## D. Araçlar ve süreç

### 21. "Neden DuckDB? MySQL / PostgreSQL daha popüler değil mi?"
Proje veritabanı **kullanmıyor**; DuckDB yalnızca dosyalara SQL ile **bakmak** için. MySQL/PostgreSQL bir uygulamanın
canlı verisi (OLTP: kayıt, güncelleme) için sunucu veritabanı; 24 milyon satırı önce içe aktarmak gerekir. DuckDB
analiz (OLAP) için, sunucusuz, parquet'i olduğu yerden okur. Web sitesinde kullanıcı kaydı olursa orada PostgreSQL
mantıklıdır.

### 22. Gerçek bir olay: bozulan dosya ve DVC
`genome_pred_top.parquet` dosyası bir **metin düzenleyicide açılıp kaydedilmiş**: ikili (binary) dosyanın anlaşılmayan
baytları "�" ile değişmiş, dosya 28.096 byte'tan 40.277 byte'a şişip okunamaz hâle gelmiş. **DVC** dosyanın
değiştiğini `dvc status` ile yakaladı, `dvc checkout` doğru kopyayı 1 saniyede geri getirdi. Ders: parquet/npz
dosyalarını metin düzenleyicide açıp kaydetme. "Neden DVC?" sorusunun gerçek cevabı.

### 23. Açık sorun: yeni filmler kendi aralarında kümeleniyor (Bölüm 15'te çözülecek)
Yeni filmler kataloğun **%9,3**'ü ama yeni filmlerin komşularının **%54**'ü yeni film (beklenenin ~6 katı). Ters Yüz
2'nin komşularında Ters Yüz (2015) ancak **49.** sırada; Ters Yüz'ün komşularında Ters Yüz 2 **yok.** Sebep: metinden
tahmin edilen Genome ortalamaya çekilmiş ve bütün tahminler aynı yönde hata yapıyor; kosinüs bu ortak hatayı benzerlik
sanıyor. Plan ve sunum hikâyesi: "sorunu bulduk → ölçtük → sebebini anladık → çözdük → çözümü ölçtük."

---

## Kendini dene

1. Uzun tablo ile matris arasındaki fark nedir? Neden benzerlik için `groupby` yetmez?
2. Matrisin boyutu neden 162.242 × 13.172? Kaç hücresi dolu?
3. Toy Story–Testere örneğinde ham kosinüs neden +0,82 çıkıyor?
4. Hiç puanı olmayan bir filmde hibrit formül neye dönüşür?
5. τ web sitesindeki yeni bir kullanıcıda neden devreye girmez?
