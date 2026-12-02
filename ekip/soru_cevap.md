# Soru-cevap hazırlığı

Yönerge: Sunumdan sonra 3 dakika soru var ve **herkes cevap verebilmeli.** Aşağıdaki cevaplar kısa tutuldu;
ezberlemek yerine mantığını anlayın. Sayılar `sayilar.md` dosyasından.

---

## A. Yöntem

**1. Neden KNN? Neden User-KNN değil de Item-KNN?**
İkisi aynı doğrulukta: NDCG@10 0,124'e 0,126, ve fark istatistiksel olarak anlamlı değil. Item-KNN'yi üç nedenle
seçtik. (1) Kataloğun 3 kat daha büyük kısmını öneriyor (kapsama %17,8'e %5,4). (2) Film komşulukları bir kez
hesaplanıp saklanabiliyor, bu yüzden sitede öneri 10 ms'nin altında çıkıyor. (3) "Şu filmi beğendiğin için"
diye doğal bir açıklama verebiliyor.

**2. K değerini nasıl seçtiniz?**
50, 100 ve 200'ü denedik ve doğrulama verisinde en iyisini seçtik: 50. Aynı aramada λ, γ ve τ ayarlarını da
seçtik; toplam 72 deneme. En kötü ve en iyi ayar arasındaki fark küçük (doğrulamada 0,081 ile 0,087), yani
model ayarlara çok duyarlı değil.

**3. Benzerliği nasıl ölçüyorsunuz?**
Adjusted kosinüs. Her filmi, onu puanlayan kullanıcıların puanlarından oluşan bir vektör olarak düşünüyoruz.
Önce her kullanıcının kendi ortalamasını puanlarından çıkarıyoruz, çünkü bazı kullanıcılar her şeye yüksek,
bazıları düşük puan verir. Sonra iki film vektörü arasındaki açının kosinüsünü alıyoruz. Doğrulamada ham
kosinüsten daha iyi sonuç verdi.

**4. λ (büzülme) ne işe yarıyor?**
İki filmi yalnızca 3 kişi birlikte puanlamışsa, aralarındaki benzerlik tesadüf olabilir. `w = n / (n + λ)`
ağırlığı az kanıtlı benzerlikleri küçültür: λ = 100 için 100 ortak izleyicide ağırlık 0,5, 10.000 ortak
izleyicide 0,99.

**5. "İçeriğe doğru büzülme" ne demek? Sizin katkınız ne?**
Klasik büzülme, az kanıtlı benzerliği **sıfıra** çeker. Biz o benzerliği sıfır yerine Tag Genome etiketlerinin
benzerliğine çekiyoruz. Kanıt çoksa benzerlik davranıştan, azsa içerikten gelir. Hiç puanı olmayan bir filmde
benzerlik tamamen içerik olur. Klasik KNN yeni filmlerde 0,008 alırken hibrit bu sayede 0,112 aldı.

**6. Hibrit bilinen filmlerde neden daha iyi değil?**
162 bin kullanıcı varken bilinen filmlerin davranış verisi zaten çok bol; içerik yeni bir bilgi eklemiyor.
Ama zarar da vermiyor: ikisi de 0,124 ve fark anlamlı değil. Hibritin değeri yeni filmlerde ortaya çıkıyor.

**7. τ (yakınlık ağırlığı) neden var?**
Zevkler zamanla değişiyor. Bir yıl önceki puanın etkisi e^(−1) ≈ 0,37'ye iner. 36 ayar kombinasyonunun
hepsinde doğrulama sonucunu %2,5–3,9 artırdı.

## B. Veri

**8. Neden film başına en az 50 puan eşiği?**
Az puanlı filmlerde benzerlik güvenilmez. 50 eşiğinde filmlerin %78'i atılıyor ama puanların yalnızca %1,4'ü
gidiyor. Kalan filmlerin %99,98'inin Tag Genome etiketi var. 10, 20, 50, 100, 200 ve 500 eşiklerini karşılaştırdık
(`reports/explore/stats.json`).

**9. Neden zamana göre böldünüz?**
Rastgele bölseydik model, bir kullanıcının 2019'daki puanlarını görüp 2015'teki puanlarını "tahmin ederdi".
Buna sızıntı denir ve sonuçları sahte biçimde iyi gösterir. Biz her kullanıcının en yeni %20 puanını test
olarak ayırdık ve her kullanıcıda eğitimin testten önce bittiğini kontrol ettik: 0 ihlal.

**10. Tag Genome nedir?**
GroupLens'in MovieLens için hazırladığı bir veri seti. Her film ile 1.128 etiketin her biri için 0–1 arası bir
"ne kadar uyuyor" puanı içeriyor. Bu puanlar, kullanıcı etiketleri, puanlar ve metin yorumlarından eğitilmiş bir
modelle hesaplanmış (Vig, Sen ve Riedl, 2012).

**11. 2020–2026 filmlerinin Tag Genome'u yok. Nasıl öneriyorsunuz?**
Etiketlerini TMDB metninden tahmin ettik. Kullandığımız metinler: konu özeti, anahtar kelimeler, türler, yönetmen ve
oyuncular. Bunları TF-IDF ile sayısallaştırdık. Ardından iki tahmini birleştirdik: Ridge regresyonu ve metni
en çok benzeyen eski filmlerin Genome ortalaması. Doğrulamada (etiketi gizlenen 1.263 eski film) tahmin ile
gerçek etiketler arasındaki kosinüs benzerliği 0,65 çıktı. Yeni film rafında tahmini etiketlerle 0,070,
gerçek etiketlerle 0,112 alıyoruz.

## C. Değerlendirme

**12. Bilimkurgu seven birine yeni filmlerde "The Great Flood" çıkıyor. Neden?**
Bilinen bir zayıflık. Yeni filmlerin etiketleri tahmini; bu filmin tahmini etiketleri "visually appealing"
gibi genel etiketler üzerinden Yıldızlararası'na yakın çıkıyor. Puan verisi olsaydı davranış benzerliği bunu
düzeltirdi. Model kartında sınırlılık olarak yazdık.

**13. NDCG nedir? Neden RMSE kullanmadınız?**
NDCG@10, kullanıcının gerçekten beğendiği filmlerin ilk 10 öneride kaç tane ve ne kadar üstte olduğunu ölçer.
Üst sıradaki isabet daha değerlidir. Kullanıcı bir film listesi görüyor, puan tahmini görmüyor; bu yüzden
sıralamayı ölçtük. RMSE puan tahmininin hatasını ölçer ve iyi bir RMSE iyi bir ilk 10 listesi garanti etmez.

**14. 0,124 düşük değil mi?**
Görev zor: 13 bin filmden 10 tane seçip kullanıcının **gelecekte** puanlayacağı filmleri tutturmaya
çalışıyoruz. Önemli olan karşılaştırma: herkese popüler filmleri öneren yöntem 0,073 alıyor. Bizimki her iki
kullanıcıdan birinde (Hit@10 %47) ilk 10'a beğeneceği bir film koyuyor.

**15. Bootstrap nedir, neden kullandınız?**
10.000 test kullanıcısından 1.000 kez rastgele yeniden örnek çektik (aynı kişi birden fazla seçilebilir).
Her seferinde iki modelin farkını hesapladık. Farkların %95'i +0,048 ile +0,055 arasında; aralık sıfırı
içermediği için fark tesadüf değil.

**16. Önerileriniz popüler filmlere mi kayıyor?**
Evet, önerilerin yaklaşık %99'u en popüler %20 filmden geliyor. Bu, puan verisinden öğrenen yöntemlerin bilinen
bir eğilimi. Yine de popülerlik yöntemine göre çok daha çeşitli: önerilerde kataloğun %18,7'si görünüyor,
popülerlikte yalnızca %1,3'ü.

## D. Sistem ve ürün

**17. Hiç puanı olmayan yeni bir kullanıcıya ne öneriyorsunuz?**
Popüler filmleri. Sitede yeni kullanıcıdan önce 5 film seçmesini istiyoruz; seçtiği anda kişisel öneriler başlıyor.

**18. Sistem ne kadar hızlı? 25 milyon puanı her seferinde mi işliyor?**
Hayır. Ağır hesap bir kez yapılıyor: 14.529 filmin her biri için en yakın 50 komşu, toplam ~23 MB. Site
yalnızca bu dosyaları kullanıyor; dosyaları yüklemek 0,1 saniye, bir öneri listesi 10 ms'den kısa sürüyor.

**19. Projeyi nasıl tekrar üretilebilir yaptınız?**
Bütün adımlar bir DVC pipeline'ında: indir, filtrele, zenginleştir, böl, eğit, değerlendir, dışa aktar.
Bütün ayarlar `params.yaml` dosyasında, rastgelelik sabit bir tohumla (42) kontrol ediliyor. `dvc repro`
komutu aynı sonuçları yeniden üretir. Ayrıca 25 birim testi ve GitHub üzerinde otomatik test (CI) var.

**20. Sinir ağı daha iyiyse neden ana model değil?**
Sinir ağı (SASRec) gerçekten daha iyi sıralıyor: NDCG@10 0,152'ye karşı 0,124, fark anlamlı. Ama ödevin konusu KNN. KNN önerisini açıklayabiliyor ("şu filmi
sevdiğin için"), içerikle birleşerek hiç puanı olmayan yeni filmleri önerebiliyor ve sitede GPU gerektirmeden
anında çalışıyor. Sinir ağını, doğruluğun sınırını görmek için aynı kurallarla yaptığımız bir deney olarak sunduk.

**21. Yapay zekâ araçlarını nasıl kullandınız?**
Kod yazımında ve belge taslaklarında Claude Code'dan (Anthropic) yardım aldık; bunu raporda belirttik. Ancak
her tasarım kararını biz verdik ve her sayıyı kendi çalıştırdığımız deneylerden aldık. Her parçanın nasıl
çalıştığını açıklayabiliyoruz; bu soru-cevap dosyası da bunun için hazırlandı.

**22. Veri lisansı ve gizlilik?**
MovieLens araştırma ve eğitim amaçlı kullanılabilir ama yeniden dağıtılamaz; bu yüzden ham veri GitHub'da yok.
Kullanıcılar anonim numaralarla temsil ediliyor. TMDB verisini kullanım koşullarına uygun olarak atıfla
kullanıyoruz.

## E. Projeyi öğrenirken çıkan sorular

Bu sorular projeyi satır satır öğrenirken gerçekten soruldu; ayrıntılı cevaplar `egitim/21_kilit_sorular.md` içinde.

**23. Veriyi nasıl temizlediniz?**
Temizlemeye gerek kalmadı: tekrarlanan puan 0, aralık dışı puan 0. Biz veriyi **filtreledik** (az puanlı filmler ve
kullanıcılar) ve **dönüştürdük** (numaralama, zamana göre sıralama, parquet).

**24. 1000'den fazla puan alan filmleri aykırı değer olarak çıkarmadınız mı?**
Hayır. Aykırı değer hatalı ölçüm demektir; 81 bin kişinin puanladığı Pulp Fiction hatalı değil, gerçekten popüler.
Asıl risk popülerlik yanlılığı; onu popülerlik taban çizgisiyle karşılaştırarak kontrol ettik (0,073'e karşı 0,124).

**25. Az izlenmiş (niş) filmleri hiç öneremiyor musunuz?**
50'den az puanlı filmleri öneremiyoruz; bilinçli bir takas. O filmler puanların yalnızca %1,4'ünü taşıyor ve 12 kişinin
puanından çıkan benzerlik tesadüf olurdu. Puanı hiç olmayan filmler için içerik tabanlı yol kurduk (yeni filmler);
aynı yöntem eski niş filmlere de uygulanabilir.

**26. Puan tablosunu modele nasıl soktunuz? groupby mı yaptınız?**
Hayır, kullanıcı × film **matrisine** çevirdik (162.242 × 13.172, hücrelerin %1,15'i dolu). groupby her filmi tek bir
ortalamaya indirir ve kimin puan verdiğini kaybeder; benzerlik için aynı kişinin iki filme verdiği puanları yan yana
görmemiz gerekiyor. Boş hücreleri saklamayan seyrek matris (SciPy `csr_matrix`) kullandık.

**27. Bu bir feature engineering çalışması mı? Model ne öğreniyor?**
KNN bellek tabanlı bir yöntem; ağırlık öğrenmez. "Eğitim", filmler arası benzerlik tablosunu hesaplayıp her film için
en yakın 50 komşuyu saklamak. Kullanıcı ortalamasını çıkarmak ön işleme. Klasik feature engineering yeni filmlerde var:
TMDB metnini TF-IDF ile sayılara çevirip Genome etiketlerini tahmin ediyoruz.

**28. Neden ham kosinüs değil de adjusted kosinüs?**
Puanların hepsi pozitif olduğu için ham kosinüs her şeyi benzer gösterir. Küçük örneğimizde Toy Story ile Testere ham
kosinüsle +0,82 ("çok benzer"), adjusted kosinüsle −0,89 (zıt) çıkıyor. Adjusted, puanı kişinin kendi ortalamasına
göre okur: 4 puan cömert biri için hayal kırıklığı, cimri biri için büyük beğeni. Ölçtük: ham kosinüs %12 daha kötü.

**29. Bir öneriyi nasıl açıklıyorsunuz?**
Skor, kullanıcının izlediği filmlerin "oylarının" toplamı. Her filmin skoruna hangi izlenen filmden ne kadar katkı
geldiğini biliyoruz. Örneğin Toy Story ve Up'a 5 veren birine VOL-İ öneriliyor ve katkının çoğu Up'tan geliyor:
"Up'ı sevdiğin için."

**30. τ (yakınlık ağırlığı) web sitesinde de çalışıyor mu?**
Hayır. Sitedeki yeni kullanıcının puanlarının zamanı yok; τ yalnızca geçmiş verideki ölçümde devreye giriyor (NDCG'yi
%2,8 artırdı). Kaldırmayı tartıştık; "zevkler zamanla değişir" fikri anlatmaya değer olduğu için tuttuk.

**31. Hibrit, ortak izleyicisi az olan filmlerde ne yapıyor?**
Davranış benzerliğine güveni ortak izleyici sayısıyla ölçüyor (w = n / (n + 100)). Örnek: iki az bilinen filmin
davranış benzerliği 0,198 ama yalnızca 9 ortak izleyiciden; w = 0,083 olduğu için benzerlik çoğunlukla içerikten
geliyor ve 0,026'ya iniyor. Hiç puanı olmayan Dune: Bölüm İki, tamamen içerikle Dune'un komşusu oluyor.

**32. Neden DVC kullandınız?**
Her aşamanın girdisini, çıktısını ve ayarını izliyor; yalnızca değişen aşamayı yeniden çalıştırıyor. Gerçek bir örnek
yaşadık: bir parquet dosyası metin düzenleyicide açılıp kaydedilince bozuldu. `dvc status` değişikliği yakaladı,
`dvc checkout` doğru kopyayı saniyeler içinde geri getirdi.
