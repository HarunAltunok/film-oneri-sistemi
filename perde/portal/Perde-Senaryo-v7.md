# Perde · Beş filmden on öneriye

27 sahne · 13:30 anlatım + 1:00 canlı deneme · 4 konuşmacı

İleri için sağ ok veya Page Down. 25. sahnede bir ek ileriyle sonucu açın. F tam ekran, B bölümler, N ekrana yansıyan notlar, D uygulama, M hareket.

## 01 · I  /  Perde

00:00 – 00:29 · Harun

Merhabalar arkadaşlar, hepiniz hoş geldiniz. Bugün film öneri algoritmalarının yıllar içinde nasıl değiştiğini, sizin de katılacağınız küçük bir deneyle anlatmak istiyoruz. Önce bir düşünün. En son ne zaman bir platform size bir film önerdi ve siz de “Tam benlik!” dediniz?

Spotify Wrapped bir yılın izini çıkarıyor. Peki elimizde sadece beş film olsa, bir insanın sinema zevki hakkında ne söyleyebilirdik?

> “Tam benlik” sorusunda iki saniye bekle.

*Perde · Proje kodu ve yayınlar · Kaynaklar*

## 02 · I  /  Soğuk başlangıç

00:29 – 00:58 · Harun

Birkaç ay sonra mezun olacak mühendisler olarak, türlerden yola çıkıp regresyonla bir puan tahmin edebilirdik. Biz daha zor bir soru seçtik. Yeni bir kullanıcının geçmişi yok. Yalnızca sevdiği şu beş filmi biliyoruz. Sıraları da anlamsız. Ona önereceğimiz on filmi nasıl seçeriz? Siz de bir film düşünün. Sonunda karşılaştıracağız.

> Salona dört saniye bırak. Sözü ikinci konuşmacıya ver.

*Perde · Proje kodu ve yayınlar · Kaynaklar*

## 03 · I  /  Ürünün komşusu

00:58 – 01:25 · 2. konuşmacı

2003’te Amazon’un anlattığı yöntemde her ürünün en yakın komşularını önceden buluyoruz. Bu örnekte sütunlar kitaplar, satırlar müşteriler. Her kitabı üç kişi almış. İkisini de alan iki kişi var. Sütunların kosinüsü iki bölü üç. Film tabanlı KNN’de de aynı fikirle komşu buluyoruz. Peki insanlardan sıfır ve bir yerine yıldız alırsak?

> İleri tuşuyla sonraki sahneye geç.

*Linden, Smith ve York · Amazon.com Recommendations, 2003*

## 04 · I  /  Netflix Prize

01:25 – 02:00 · 2. konuşmacı

Netflix, 2006’da Cinematch’in puan tahmin hatasını yüzde on azaltana bir milyon dolar vadetti. Yarışmada öne çıkan matris ayrıştırma, kullanıcı ve film için gizli özellikler öğreniyor. İki vektörün iç çarpımı puanı yaklaşık veriyor. 2009’da BellKor’s Pragmatic Chaos farklı modelleri birleştirerek RMSE’yi yüzde 10,06 düşürdü ve kazandı. Bizim sorumuz biraz farklı. Doğru filmi listenin başına koyabiliyor muyuz?

> RMSE, hata karelerinin ortalamasının karekökü. Küçük değer daha iyi. Formül, sabit terimleri dışarıda bırakan temel modeli gösteriyor.

*Netflix TechBlog · Cinematch ve Netflix Prize sonuç tablosu*

## 05 · I  /  İki derin ağ

02:00 – 02:30 · 2. konuşmacı

Puanı iyi tahmin etsek bile milyonlarca videoyu her istekte tek tek değerlendirmek pahalı. Google’ın 2016’da yayımladığı YouTube mimarisinde iki derin sinir ağı var. Aday üretim ağı, izleme geçmişinden bir kullanıcı vektörü oluşturup yakın videoları buluyor. Sıralama ağı, bu kısa listeyi beklenen izleme süresine göre değerlendiriyor. İlk ağ bir videoyu kaçırırsa ikincisi onu kurtarabilir mi?

> İleri tuşuyla sonraki sahneye geç.

*Covington, Adams ve Sargin · RecSys 2016*

## 06 · I  /  Üç sinir ağı

02:30 – 03:00 · 2. konuşmacı

2018’de UC San Diego’dan Kang ve McAuley, SASRec’i yayımladı. Bu ağ öz dikkatle geçmişte hangi adımlara bakacağını öğreniyor. 2020’de Xiangnan He ve ekibinin LightGCN’i, kullanıcılarla filmler arasındaki bağlantılardan öğrenen bir çizge sinir ağı. 2024’te Meta’dan Jiaqi Zhai ve ekibi, uzun etkileşim dizilerini işlemek için HSTU’yu geliştirdi. Biz üçünü de denedik. Bu ağlara ne verdiğimizi görmek için verimize bakalım.

> Üçüncü konuşmacıya geç.

*SASRec (2018), LightGCN (2020), HSTU (2024) · Yayın bağlantıları kaynaklarda*

## 07 · II  /  Filmden veriye

03:00 – 03:42 · 3. konuşmacı

MovieLens, Minnesota Üniversitesi’nin GroupLens ekibinin film öneri servisi. 25M veri setindeki her puan kaydı bize kullanıcıyı, filmi, puanı ve zamanı veriyor. Film başına en az elli puan, kullanıcı başına en az yirmi film şartını tekrar tekrar uyguladık. Geriye yaklaşık 24,6 milyon puan kaldı.

Tag Genome, kapsadığı her film için 1.128 etiketin uygunluğunu ayrı ayrı puanlıyor. Mesela Ucuz Roman’da kara mizah etiketi 0,985. Güncel filmlere ulaşmak için de The Movie Database’in, yani TMDB’nin API’sinden 1.357 yeni film aldık.

> İleri tuşuyla sonraki sahneye geç.

*MovieLens 25M README · TMDB Discover API · reports/filter ve reports/genome*

## 08 · II  /  Puanlama zamanı

03:42 – 04:17 · 3. konuşmacı

İlk eğitim düzeninde yüz kaydı olan bir kişiyi düşünün. Puanlama sırasıyla ilk 72 kayıt eğitim, sekiz kayıt doğrulama, son yirmi test. Ama iki puan arasındaki ortanca süre dokuz saniye. Peş peşe iki film izlenmiş olabilir mi? İnsanlar eski filmleri topluca puanlayabiliyor. Eğitilmiş ağırlıkları koruduk. Beş film deneyinde izleme sırası varsayımını kaldırdık.

> Dokuz saniyeyi söyledikten sonra dur. Eğitim ve değerlendirme ayrımını vurgula.

*SIRASIZ.md · Woolridge, Wilner ve Glick (2021) · Hidasi ve Czapp (2023)*

## 09 · II  /  Tarihsiz sınav

04:17 – 04:56 · 3. konuşmacı

Ham veride puanları eğitim matrisine hiç girmeyen 299 kişi bulduk. Katalogda en az altı beğenisi olan 255 kişiden rastgele beş film aldık. Kalan yüksek puanları sakladık. Her kullanıcı için on kez çektik. Aynı beşli tekrarlanabiliyor. Burada iki bin beş yüz elli ayrı insan yok. Belirsizliği hesaplarken de kişileri örnekledik.

Hit, ilk onda en az bir saklı beğeni var mı diye sorar. NDCG doğru filmi üste koymayı ödüllendirir. Aynı kişinin on denemesi ilişkili. Bu yüzden iki yöntemi aynı kişilerle karşılaştırıp kullanıcıları geri koyarak beş bin kez örnekledik.

> Güven aralığının birimini vurgula. 255 kişi var.

*Perde · deneyler/bes_sirali/SIRASIZ.md*

## 10 · II  /  Bir adayın yolculuğu

04:56 – 05:13 · 3. konuşmacı

Şimdi ilk beş filmimize dönelim. Ucuz Roman’ın listede nasıl yükseldiğini izleyeceğiz. Önce hangi filmler yarışacak, sonra bunlar hangi sıraya girecek, en son da beş seçimin kaçı listede temsil edilecek?

> İleri tuşuyla sonraki sahneye geç.

*Perde · deneyler/bes_sirali/SIRASIZ.md*

## 11 · II  /  Hibrit KNN

05:13 – 05:55 · 3. konuşmacı

Herkesin puan ölçeği farklı. Ortalamanız üçse dört yıldız artı bir, dört buçuksa eksi yarım demek. Kişi ortalamasını çıkarıp film sütunlarının kosinüsünü aldık. Ucuz Roman ile Dövüş Kulübü’nü birlikte puanlayan 24 bin 568 kişi var. Parazit ile Ucuz Roman’da sayı kırka düşüyor. Bu durumda puan ağırlığı kırk bölü yüz kırk. Kalan ağırlığı dörtte bir ölçekli Genome benzerliğine veriyoruz. Her film için en yakın elli komşuyu saklıyoruz.

> Kaydırıcı 40’a gelince formüldeki n değerini göster.

*Perde · Proje kodu ve yayınlar · Kaynaklar*

## 12 · II  /  Film vektörleri

05:55 – 06:22 · 3. konuşmacı

Dövüş Kulübü ile Ucuz Roman’ın İngilizce özetlerini hazır MiniLM modeline verdik. ONNX Runtime’da çalıştırdığımız bu dil modeli her özeti 384 sayıyla temsil ediyor. Merkezlediğimiz vektörlerin kosinüsü yaklaşık 0,198. Burada iki bin kırk sekiz filmi üç boyuta indirerek çizdik. Benzerliği özgün uzayda hesapladık. Peki aynı insanlar ikisini de seviyor mu?

> Koridorun noktalara dönüşmesini bekle. PCA yalnızca görselleştirmede kullanılıyor.

*Perde · Proje kodu ve yayınlar · Kaynaklar*

## 13 · II  /  LightGCN

06:22 – 06:54 · 3. konuşmacı

Dört ve üzerindeki puanları birer bağlantı saydık. Böylece yaklaşık yedi milyon kenarlı bir kullanıcı ve film çizgesi kurduk. LightGCN’de bir adımda filmden izleyiciye, iki adımda aynı izleyicinin sevdiği başka filmlere ulaşıyoruz. Bağlantı sayılarına göre ağırlıklandırıp başlangıçla üç katmanın ortalamasını aldık. Aynı iki filmin bu uzaydaki kosinüsü neredeyse bir. Ama diğer üç seçim de aynı derecede yakın. Bu ölçü tek başına onları zor ayırıyor. Şimdi etkileşimlerin sırasına bakalım.

> Sözü dördüncü konuşmacıya ver.

*Perde · Proje kodu ve yayınlar · Kaynaklar*

## 14 · II  /  SASRec

06:54 – 07:31 · 4. konuşmacı

MovieLens’te filmlerin hangi sırayla puanlandığını biliyoruz. Bir diziyi bir adım kaydırarak eğitim hedefimizi oluşturduk. Örneğin ilk iki filmden üçüncüyü tahmin etmeye çalışıyoruz. Gri üçgen, modelin geleceği görmesini engelleyen maske.

Şimdi turuncu satıra bakın. İlk katmanın ilk dikkat başlığında, son konumdaki Baba’dan Parazit’e giden ağırlık yüzde 39. Sırayı ters çevirince bu kez son konumda Parazit var. Kendi konumuna yüzde 71 ağırlık veriyor. Oysa kullanıcı yalnızca beş filmi seçti. Tıklama sırasına güvenebilir miyiz?

> Baba satırını takip et. Örnek sıra otomatik ters döner. Dikkat katsayısı bir beğeni olasılığı vermez.

*Perde · Proje kodu ve yayınlar · Kaynaklar*

## 15 · II  /  Eğitim eğrileri

07:31 – 07:58 · 4. konuşmacı

SASRec ve HSTU uyarlamalarımızı PyTorch ve CUDA ile eğittik. Sıradaki film tahmininde çapraz entropi kaybını AdamW ile küçülttük. Grafiğe bakın. SASRec’in eğitim kaybı son turda daha düşük. Ama doğrulama sıralaması otuzuncu turda en iyi. Bu yüzden o ağırlıkları geri yükledik. HSTU’da da yirmi altıncı turu seçtik. Şimdi sıranın etkisini kaldıralım.

> İleri tuşuyla sonraki sahneye geç.

*deneyler/sinir_agi/sonuclar · SASRec ve HSTU gecmis.csv*

## 16 · II  /  120 olası sıra

07:58 – 08:21 · 4. konuşmacı

Beş filmi dizmek için ilk sırada beş, ikinci sırada dört seçeneğim var. Böyle devam edersem 120 farklı diziliş elde ediyorum. Hepsini SASRec’e verdik. Her dizinin sonundaki 128 boyutlu vektörleri ortaladık. Tıklama sırasını değiştirince aynı diziliş kümesini elde ediyoruz. Ortalamamız da aynı kalıyor.

> İleri tuşuyla sonraki sahneye geç.

*Perde · deneyler/bes_sirali/SIRASIZ.md*

## 17 · II  /  Aday havuzu

08:21 – 08:38 · 4. konuşmacı

Şimdi hibrit KNN’den en fazla elli aday alıyoruz. SASRec’ten de bu listede bulunmayan yirmi film ekliyoruz. Örneğimizde yetmiş farklı aday var. Bu aşamada kapsama önemli. Hedef havuza giremezse bir sonraki modelin onu seçme şansı sıfır.

> Harun sıralama ile devam eder.

*Perde · deneyler/bes_sirali/SIRASIZ.md*

## 18 · II  /  LambdaRank

08:38 – 09:21 · Harun

Ucuz Roman’ın KNN puanına iki seçim katkı veriyor. Yaklaşık yüzde 52’si Dövüş Kulübü’nden, kalanı Baba’dan. Sonra her aday için 34 özellik hesapladık. Model bu özellikleri nasıl kullanacağını nereden öğrendi?

Eğitimde aynı profilin adaylarını bir grupta tuttuk. Sonraki yüksek puanlarla eşleşenlere bir, diğerlerine sıfır etiketi verdik. LightGBM’in LambdaRank hedefi, iki adayı yer değiştirmenin sıralama kalitesine etkisini hesaba katıyor. Üst sıralardaki hatalar daha ağır basıyor. Şimdi turuncu yolu izleyin. 220 ağacın yaprak puanlarını toplayınca Ucuz Roman birinci oluyor.

> İleri tuşuyla sonraki sahneye geç.

*Perde · deneyler/bes_sirali/SIRASIZ.md*

## 19 · II  /  Son iki sıra

09:21 – 09:44 · Harun

Bu defa beş seçimden hangileri listede karşılık buldu, ona bakalım. İlk sekizi koruduk. Son iki sırada, henüz temsil edilmeyen seçimlere pozitif KNN bağı olan filmlere öncelik verdik. Köpek Adası kırk dokuzdan dokuza yükseldi. Parazit de temsil edildi. Peki bu karar kaç isabete mal oldu?

> Önce dört seçim temsil ediliyor. Dengeleme otomatik açıldığında beşinci seçimi göster.

*Perde · deneyler/bes_sirali/SIRASIZ.md*

## 20 · III  /  Aday ve isabet

09:44 – 10:23 · Harun

İlk ağ kaçırırsa ne olur diye sormuştuk. 434 denemede hiçbir hedef havuza girmedi. 651 denemede hedef vardı ama ilk ona çıkamadı. Geriye 1.465 isabet, yani yüzde 57,45 kaldı. Bu, herkese popüler filmleri vermekten 20,51 yüzde puan daha yüksek. Önceki sürümden fark 4,08 puan. Güven aralığı sıfırın üzerinde. Hem havuz hem sıralayıcı değiştiği için kazancı tek bir modele yazamıyoruz.

> İleri tuşuyla sonraki sahneye geç.

*Perde · deneyler/bes_sirali/SIRASIZ.md*

## 21 · III  /  Mimari katkı deneyi

10:23 – 10:59 · Harun

Aynı adayları tutup sıralayıcıyı bazı özellikleri çıkararak yeniden eğittik. MiniLM özetlerini çıkarınca isabet 1,96 yüzde puan yükseldi. LightGCN’i çıkarınca farkın aralığı sıfırı içerdi. Ayrı bir deneyde yirmi sinir ağı adayını SASRec ve HSTU arasında paylaştırdık. İsabet 1,18 puan arttı ama belirsizlik sürüyor. İkinci ağı eklemedik. Aynı kullanıcılarla seçenekler denediğimiz için yeni bir grupta doğrulama gerekiyor.

> HSTU deneyi aday havuzunu değiştiriyor. Tablodaki satırlardan ayrı tut.

*perde/sahne_v3/measure.py · audit.json · 5.000 kişi bazlı bootstrap tekrarı*

## 22 · III  /  Keşfin bedeli

10:59 – 11:27 · Harun

Mavi hapla mevcut listeyi koruyoruz. Kırmızıyla son sırada daha az bilinen bir filme şans veriyoruz. En çok puanlanan 132 film, önerilerin yaklaşık yüzde kırkını kaplıyor. Son iki sırayı dengeleyince toplamda 245 farklı film daha gösterdik. İki isabet kaybettik. Keşif için ilk dokuzu koruyup yirminci sıraya kadar baktık. Bu kez 155 film daha kazanıp yirmi isabet kaybettik.

> İleri tuşuyla sonraki sahneye geç.

*discover.py · Hit@10 farkı −0,78 puan · %95 aralık [−1,33 ile −0,24]*

## 23 · III  /  Sinematik zevk haritası

11:27 – 12:05 · Harun

Başta Wrapped’den söz etmiştik. Burada beş filmin ortak etiketlerini gösteriyoruz. Her nokta bir film. 1.128 boyutu görselleştirmek için üçe indirdik. Testi özgün uzayda yaptık. Saklı beğeni profile rastgele bir filmden daha mı yakın? Yüzde 85 oranında evet. Rakibi aynı kişinin dört yıldızın altında puanladığı filmlerden seçince oran yüzde 63’e indi. Bu, üç tema başlığını doğrulamaz. Ölçtüğümüz şey profilin iki film arasında ayrım yapabilmesi.

> Rastgele rakipte 255, puanlı rakipte 233 uygun kişi var.

*profile.py · Kişi bazında %95 bootstrap aralığı · Rastgele %83,85 – %86,86 · Puanlı %60,41 – %65,26*

## 24 · III  /  On tur sonra

12:05 – 12:29 · Harun

Şimdi her turda ilk öneriyi seçtiğimizi düşünelim. Bu filmi beşliye ekleyip en eski seçimi çıkardık. Aynı işlemi on kez tekrarladık. On film arasındaki ortalama içerik uzaklığı yaklaşık yüzde 18 azaldı. İlk beşten çıkan filmler yeniden önerilebiliyor. İnsanların böyle davrandığını göstermedik. Kendi önerilerini tekrar girdi olarak alan bu sistemin nasıl değiştiğini gösterdik.

> İleri tuşuyla sonraki sahneye geç.

*feedback.py · 255 profil · İlk çekiliş · Sabit tohumla karıştırılan başlangıç sırası*

## 25 · III  /  Bir film değişirse

12:29 – 13:14 · Harun

Ağırlıkları, film vektörlerini ve ağaçları HTML içine koyduk. Şu anda JavaScript bu listeleri çevrimdışı hesaplıyor. İlk çekilişteki 255 profilde Python ve tarayıcı aynı sıralamayı üretti. Başta aklınızda tuttuğunuz film burada mı? Beş filmi ters sırada verince on öneri de yerini koruyor. Peki sadece Baba’yı Komşum Totoro ile değiştirsek kaç film kalır?

Üç film kaldı, yedi yeni film geldi. Artık ilk sırada Yürüyen Şato var.

> Sorudan sonra bir kez ilerle. İkinci liste açılır. Bir sonraki ilerleme canlı denemeye geçer.

*Perde · rankFilms · Gerçek JavaScript çıktıları*

## 26 · III  /  Perde’yi dene

13:14 – 14:14 · Harun

Şimdi sıra sizde. Salondan beş farklı film alalım. Herkes sevdiği bir film söylesin. Bakalım liste bunlardan hangilerini temsil edecek? Sonuçlar gelince, beklemediğiniz ama izlemek istediğiniz bir film varsa el kaldırın.

> D ile aç. Beş filmi seçip listeyi göster. Sunuma dön düğmesiyle geri gel, ileriyle kapanışa geç. Süre daralırsa bu sahneyi doğrudan geç.

*Çevrimdışı Perde · 14.529 filmlik katalog*

## 27 · III  /  Başladığımız soruya dönüş

14:14 – 14:30 · Harun

Bu sonuçlar kısa geçmişli bir grubun kayıtlarına dayanıyor. Sırada gerçek izleyicilerle memnuniyeti ölçmek var.

Biz sevdiğimiz filmleri mi seçiyoruz, yoksa bize gösterilen filmleri sevmeyi mi öğreniyoruz?

Teşekkür ederiz.

> Son soruyu salona bırak.

*Perde · deneyler/bes_sirali/SIRASIZ.md*

## Görüntü planı

01 · Interstellar · 2014 · 82.12 sn → 87.42 sn · Döngü

05 · The Matrix · Canlı kod yağmuru

06 · Oppenheimer · 2023 · 6.55 sn → 11.45 sn · Döngü

07 · A Beautiful Mind · 2001 · 109.1 sn → 113.6 sn · Döngü

08 · Tenet · 2020 · 84.45 sn → 88.85 sn · Döngü

10 · Pulp Fiction · 1994 · 164 sn → 174 sn · Döngü

12 · Inception · 2010 · 56 sn → 66 sn · Filmden vektörlere

15 · Whiplash · 2014 · 185 sn → 191.35 sn · Döngü

22 · The Matrix · 1999 · 255.84 sn → 262.4 sn · Döngü

27 · The Truman Show · 1998 · 49.5 sn → 58.2 sn · Döngü