"use strict";
// Bölüm süreleri canlı gösterimle birlikte dokuz dakikalık bir prova planıdır.
const talk = [
  [
    "00:00–00:30",
    "Bu akşam izlemek için bir film aradığınızı düşünün. Yeni bir uygulama açtınız ve henüz tek bir filme bile puan vermediniz. Uygulama sizi nasıl tanıyabilir? Biz Grup 9 olarak Perde’yi bu sorudan yola çıkarak geliştirdik. Birazdan birlikte beş film seçeceğiz ve sistemin hangi filmi, neden önerdiğini göreceğiz.",
    "İlk sorudan sonra kısa bir ara ver. Ekrana bakmak yerine sınıfa dön.",
    "Proje yönergesi, bölümler 2 ve 3. Perde’nin beş seçimli arayüzü.",
  ],
  [
    "00:30–01:10",
    "Örnek izleyicimiz Parazit, Büyük Budapeşte Oteli, Dövüş Kulübü, Ruhların Kaçışı ve Baba’yı seviyor. Aralarında suç filmleri de var, animasyon da. Hepsini tek bir türle tarif etmek zor. Sizce bu kişinin listesinde hangi film birinci çıkar? Bir tahmin tutun. Ayrıca bir seçimin diğerlerini gölgede bırakıp bırakmadığına da bakacağız.",
    "Filmlere sırayla dokun. Bir tahmin al. Öneriyi açıklamadan veri bölümüne geç.",
    "Perde’nin açılış kataloğundan sabit örnek. Beş filmin kimlikleri 13149, 11229, 2614, 4939 ve 764.",
  ],
  [
    "01:10–02:05",
    "MovieLens 25M yaklaşık 25 milyon puan içeriyor. Aynı filme ait kayıtları eşleştirdik. Tag Genome içerik özelliklerini, TMDB ise özetleri ve film bilgilerini sağladı. Ana modelin kapsamında 13 bin 172 film var. Yeni yapımlarla toplam sayı 14 bin 529. Şimdi bir izleyicinin puanlarını eskiden yeniye okuyalım. En yeni yaklaşık yüzde 20’yi ayırıyoruz. Kalan geçmişten dört veya üstü puan verdiği son beş filmi alıyoruz. Sarı çizgiler bu seçimleri temsil ediyor. Sağdaki dönemde yüksek puan verdiği en az bir film ilk onda mı? Birazdan göstereceğimiz isabet ölçüsü bu sorunun cevabı.",
    "Zaman çizgisinde soldan sağa ilerle. Çizgilerin şematik olduğunu belirt. Ana eğitimde kalan geçmişin son onda biri doğrulama için ayrılıyor.",
    "src/filmrec/data/split.py, deneyler/bes_film/deney.py içindeki profiles ve deneyler/bes_sirali/bagimsiz.py.",
  ],
  [
    "02:05–03:00",
    "İlk yöntemimiz KNN, yani en yakın komşular. İki filme benzer puanlar veren izleyiciler varsa bu filmleri birbirine yakın sayabiliriz. Peki ya iki filmi de puanlayan kişi sayısı çok azsa? Formüldeki n bu kişi sayısı. Ortak izleyici sayısı sıfır olduğunda puanlardan gelen katkı da sıfır. İçerik benzerliğini kullanıyoruz. Yüz ortak izleyicide puan katsayısı yarıya, 900 kişide yüzde doksana çıkıyor. Buradaki kalan payı ayrıca sıfır virgül yirmi beş ile çarpıyoruz. Bu yüzden ekrandaki yüzdeyi bir filmi sevme olasılığı gibi okumamalıyız.",
    "Sürgüyü sıfıra, yüze ve dokuz yüze taşı. KNN’nin film çiftleri arasında çalıştığını vurgula.",
    "src/filmrec/models/similarity.py içindeki blend_rows ve deneyler/bes_film/deney.py içindeki HYBRID.",
  ],
  [
    "03:00–03:55",
    "Komşuluk bize en fazla elli aday veriyor. Ama listede hiç bulunmayan bir filmi sıralayıcı öne çıkaramaz. Bu yüzden ayrı bir yöntemle yirmi yeni aday aradık. SASRec daha önceki izleyicilerin hangi filmleri hangi sırayla puanladığını öğreniyor. Burada farklı bir problemle karşılaştık. Birinin önce Baba’ya sonra Parazit’e tıklaması, bu filmleri o sırada izlediği anlamına gelmiyor. Beş filmi beş faktöriyel, yani yüz yirmi farklı sırada değerlendirip puanları ortaladık. Ortak başlangıçları tarayıcıda bir kez hesaplıyoruz. Mavi noktalar, ilk elliyle çakışmayan ek adayları gösteriyor.",
    "Akışı yeniden oynat. Aynı filmin iki kez aday olmadığını göster.",
    "deneyler/bes_sirali/vektor.py, havuz.py, motor.py ve perde/sasrec.js.",
  ],
  [
    "03:55–04:55",
    "Başta sorduğumuz sorunun cevabı Ucuz Roman. Bu film KNN üzerinden aday oldu. KNN puanının yaklaşık yüzde elli ikisi Dövüş Kulübü’nden, kalanı Baba’dan geliyor. Ama birinciliği açıklamak için bütün sıralamaya bakmalıyız. LambdaRank aynı kullanıcının adaylarını karşılaştırarak öğreniyor. Otuz dört özelliğin içinde MiniLM ile özet benzerliği, LightGCN ile izleyici ve film ilişkileri de var. Bir deneme yapalım. Yalnızca Ucuz Roman’ın dört SASRec değerini adayların ortanca düzeyine getirelim. Diğer filmlerin puanları aynı kalıyor. Film birincilikten on dokuzunculuğa düşüyor. Bu tek örnekte sıralamanın neye duyarlı olduğunu böyle görebiliyoruz.",
    "Anahtarı aç, değişimi bekle ve kapat. Bu işlemin SASRec olmadan yeniden eğitim anlamına gelmediğini söyle.",
    "perde/rank.js içindeki predict ve explainRanks, perde/pilot.js ve beş filmlik örneğin tarayıcı çıktısı.",
  ],
  [
    "04:55–05:45",
    "İlk sekiz öneri, başlangıçtaki beş filmin yalnızca üçüne KNN ile bağlanıyor. Dokuzuncu Amelie dördüncüyü ekliyor. Parazit hâlâ karşılıksız. Şimdi ilk sekizi koruyup kalan iki yeri yeniden seçelim. Kırk dokuzuncu sıradaki Köpek Adası hem Parazit’e hem Büyük Budapeşte Oteli’ne bağlanıyor. Dokuzuncu sıraya geliyor, Amelie onuncu oluyor. Bunun bir bedeli var. Daha yüksek puanlı bir aday dışarıda kalıyor. Hedefimiz beş tercihe de yer açmak. Bu değişiklik her izleyicinin daha çok film beğeneceği anlamına gelmiyor.",
    "Önce ilk hâli göster. Dengelemeyi aç ve Köpek Adası’nın yeni yerinde dur.",
    "perde/rank.js içindeki lastTwo ve deneyler/lambdarank/denge.py. Örnek listeyi finalde yeniden üret.",
  ],
  [
    "05:45–06:45",
    "İlk deneylerde bazı izleyicilerin erken puanları sıralı ağların eğitiminde vardı. Bu nedenle puan matrisinin tamamen dışında kalan kişilere ayrıca baktık. Yeterli geçmişi ve sonraki bir yüksek puanı olan iki yüz dokuz profil bulduk. Önceki Perde otuz sekiz kişinin listesinde isabet bulmuştu. Yeni sürümde sayı elli altı. Yani aynı grupta net on sekiz ek liste. Sıralama kalitesini de ölçtük. NDCG, doğru öneriyi üst sıraya koyan modeli daha fazla ödüllendiriyor. Bu değer yaklaşık sıfır virgül sıfır elli altıdan sıfır virgül sıfır doksan dörde çıktı. Seçimlerin tamamına yer verme oranı da yükseldi.",
    "Hit@10’dan NDCG@10 ve süre sekmesine geç. Süreyi Python motorunun ortanca süresi olarak oku.",
    "deneyler/bes_sirali/bagimsiz.json içindeki stats ve timings. Aynı 209 profil, tabloda toplu kalite ve istek başına Python süresi.",
  ],
  [
    "06:45–07:35",
    "İki sıralı ağı birlikte kullanınca elli sekiz isabet gördük. O zaman neden bu sürümü seçmedik? Profilleri eşleşmiş biçimde bin kez yeniden örneklediğimizde HSTU eklemenin farkı için güven aralığı sıfırı içeriyor. İki ek isabetin başka bir grupta da tekrarlanacağından emin olamıyoruz. Tek sıralı ağ daha hızlı çalışıyor. Bu grupta kısa geçmişi olan kişiler bulunduğunu da hatırlayalım. Yeni filmler için ise içerik etiketleri tahmin ediyoruz. Bu filmleri ayrı bir seçkide gösteriyoruz. Bugünkü tarihsel ölçüm onların başarısını söylemiyor.",
    "Güven aralığında sıfırı göster. Zaman varsa yeni filmler düğmesine dokun. Sonra sınıfa dön.",
    "deneyler/bes_sirali/bagimsiz.json içindeki mix_minus.only_sasrec, KARAR.md ve perde/pilot.js.",
  ],
  [
    "07:35–09:00",
    "Şimdi sözü size bırakalım. Hocam, sevdiğiniz beş filmi söyler misiniz? Bu kez seçimleri birlikte yapalım. İlk öneriyi açıp önce hangi seçimlerle bağlantılı olduğuna bakalım. Ardından sıralamasını en çok değiştiren özelliği inceleyelim. Bir filmi izledim diye işaretlediğimde listeden çıkıyor ve başka bir öneriye yer açılıyor. Son soru size. Bu listede izlemek istediğiniz en az bir film var mı? Perde’de bundan sonra ölçeceğimiz şey, kullanıcıların bu soruya verdiği cevap. Teşekkür ederiz.",
    "Yanıt beklemek için 15 saniye ayır. Gerekirse Örneği yükle ile aynı beş filmi getir. Yeni film seçilirse geniş katalog açıklamasını kullan. Hiçbir katılımcı adına oy verme.",
    "Çalışan Perde uygulaması. Birinci örnekte Neden bu film? panelini ve İzledim işlemini göster. Sonraki üç dakika soru-cevap.",
  ],
];
const questions = [
  [
    "Neden beş film?",
    "Az seçimle başlamayı bir ürün kararı olarak aldık. Beşin en iyi sayı olduğunu kanıtlamadık. Üç, beş ve yedi seçimi aynı değerlendirme düzeninde karşılaştırmak gerekir.",
  ],
  [
    "209 kişi gerçekten bağımsız mı?",
    "Puanları model matrisine girmedi. 299 dış kullanıcıdan 298’i katalogla eşleşti, 248’i beş geçmiş beğeniye ulaştı ve 209’u sonraki hedef koşulunu sağladı. Aynı veri kaynağını ve kataloğu kullandık. Bu grup model karşılaştırmasında da kullanıldı.",
  ],
  [
    "Neden 9.523 profildeki %46,78’i öne çıkarmadınız?",
    "O grubun erken puanlarını sıralı ağlar eğitimde görmüştü. Kullanıcı bazında ayrımı daha güçlü olan 209 profili sunduk. İki grubun oranlarını doğrudan karşılaştırmıyoruz.",
  ],
  [
    "%26,79 neyi gösteriyor?",
    "209 kişiden 56’sında gelecek dönemin en az bir yüksek puanını ilk onda bulduk. Gözlenmeyen puanlar insanların o filmleri sevmediğini kanıtlamaz.",
  ],
  [
    "SASRec’e neden kronolojik veri vermiyorsunuz?",
    "Ağı kronolojik puanlarla eğittik. Yeni kişinin seçimlerinde tarih yok. Çıkarımda 120 dizilişi eşit değerlendirerek tıklama sırası etkisini kaldırıyoruz.",
  ],
  [
    "LightGCN ve MiniLM her istekte çalışıyor mu?",
    "Film vektörlerini önceden hesapladık. İstek sırasında vektör yakınlıklarını hesaplıyoruz. Tek başına LightGCN’in ek faydasına ilişkin önceki deney kesin sonuç vermedi.",
  ],
  [
    "Daha çok adaya sahip olmanın etkisi ne?",
    "50’den 70’e geçiş aday sayısını ve model özelliklerini birlikte değiştiriyor. Net 18 isabeti tek başına SASRec’e atfedemeyiz. Bunun için aynı sayıda adayla kontrollü karşılaştırma gerekir.",
  ],
  [
    "HSTU daha başarılı değil mi?",
    "Bu grupta iki isabet önde. Dokuz listede kazanıp yedisinde kaybetti. Farkın %95 aralığı −2,39 ile +4,78 yüzde puan. Eşdeğerlik de kanıtlanmış değil.",
  ],
  [
    "NDCG ve Hit@10 farkı ne?",
    "Bir isabetin birinci veya onuncu sırada olması Hit@10 için aynı. NDCG isabete sırası ilerledikçe daha az ağırlık verir ve ideal sıraya göre normalleştirir.",
  ],
  [
    "Yeni film seçersem ne olur?",
    "Eğitim kapsamı dışındaki tek bir seçim geniş katalogdaki dengeli KNN yolunu açar. Ayrı keşif bölümü tahmini etiketlerle içerik yakınlığı arar.",
  ],
  [
    "49. sırayı öne almak riskli mi?",
    "Evet. Son iki yerde bir miktar sıralama puanından vazgeçiyoruz. İlk sekiz sabit kalır. Kalanlarda yeni bağlantı sayısı eşitse yüksek sıralı aday kazanır.",
  ],
  [
    "Yanıtları kim görüyor?",
    "Oylar cihazda kalır. İsteğe bağlı JSON özeti yalnızca yöntem bazında yanıt sayılarını içerir. Afiş ve sahne istekleri çevrimiçiyken TMDB’ye gider.",
  ],
  [
    "Açıklamadaki yüzdeler ne?",
    "Yalnızca KNN benzerliğinin seçimlere dağılımı. Sıra değişimi ise bir özellik grubunu medyana çektiğimiz örnek hesap. İkisi de kişisel beğeni olasılığı vermez.",
  ],
  [
    "Model internetsiz çalışır mı?",
    "Taşınabilir dosyada ağırlıklar, katalog ve sıralayıcı yerel. Ağ yoksa çevrimiçi görseller yerine yerel çizimler ve başlıklar görünür.",
  ],
  [
    "Hangi araçlardan yardım aldınız?",
    "Önceki kod ve belgelerde Claude Code, Perde’nin geliştirme, düzenleme ve testlerinde OpenAI Codex, görsellerde OpenAI görsel üretimi kullandık. Sayılar proje deneylerinden geliyor.",
  ],
];
const sources = `<p><strong>EBLG463 / Grup 9</strong><br>Yapay Zekâ ve Makine Öğrenimi<br>Dr. Savaş Ünsal</p>
<p><strong>Veri</strong><br>GroupLens, MovieLens 25M ve Tag Genome. Film bilgileri ve çevrimiçi görseller TMDB’den gelir. TMDB bu ürünü onaylamamıştır.</p>
<p><strong>Yöntemler</strong><br>Kang ve McAuley (2018), SASRec. He ve diğerleri (2020), LightGCN. Zhai ve diğerleri (2024), HSTU. LightGBM LambdaRank ve sentence-transformers/all-MiniLM-L6-v2.</p>
<p><strong>Deney kayıtları</strong><br><a target="_blank" rel="noopener" href="https://github.com/HarunAltunok/film-oneri-sistemi/tree/codex/perde-sunum/deneyler/bes_sirali">Grup 9, beş film deneyleri</a>. Bölüm notlarında ilgili kod ve ölçüm dosyaları yer alıyor.</p>
<p><strong>Araçlar</strong><br>Kod ve belge hazırlığında Claude Code ve OpenAI Codex kullandık. Kapak ve ilk 12 film çizimini OpenAI görsel üretimiyle hazırladık. Yazı tipleri DM Sans ve Instrument Serif.</p>`;
if (typeof module !== "undefined") module.exports = { talk, questions };
