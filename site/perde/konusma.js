"use strict";
// Bölüm süreleri canlı gösterimle birlikte dokuz dakikalık bir prova planıdır.
const talk = [
  [
    "00:00–00:20",
    "Bir sıralı model izleyicinin geçmişinden öğrenir. Peki elimizde yalnızca sevdiği beş film varsa ve hangi sırayla izlediğini bilmiyorsak bu modeli nasıl kullanabiliriz? Perde’de çözmeye çalıştığımız asıl problem bu. Bir önerinin hangi hesaplardan geçtiğini birlikte izleyeceğiz.",
    "Makarayı kısa bir hareketle çevir. Beş seçimin sırasız olduğunu vurgula.",
    "deneyler/bes_sirali/vektor.py ve perde/sasrec.js.",
  ],
  [
    "00:20–00:50",
    "Önce iş bölümüne bakalım. Python tarafında pandas ile veriyi hazırladık. Seyrek matrisler sayesinde hiç verilmemiş milyarlarca puanı bellekte tutmuyoruz. PyTorch ile iki farklı ağı eğittik. Hazır metin modelini ONNX Runtime ile çalıştırdık. LightGBM bunlardan gelen özelliklerle sıralamayı öğrendi. Son adımda modeli tarayıcıya taşıdık.",
    "Katmanlardan iki tanesini seç. Model eğitimi ile sunumdaki üç boyutlu çizimin farklı işler olduğunu söyle.",
    "src/filmrec, deneyler/anlamsal/vektor.py, deneyler/bes_sirali ve perde/rank.js.",
  ],
  [
    "00:50–01:30",
    "MovieLens 25M bize yaklaşık 25 milyon puan verdi. Tag Genome içerik etiketlerini, TMDB ise film bilgilerini ve özetleri sağladı. Bir izleyicinin kayıtlarını eskiden yeniye sıralıyoruz. En yeni yüzde yirmiyi ayırıyoruz. Geçmişte en az dört puan verdiği son beş filmi sisteme gösteriyoruz. Ayırdığımız dönemde yüksek puan verdiği en az bir filmi ilk on öneriye koyabilirsek bir isabet sayıyoruz. Bu, geleceği geçmişten tahmin etme deneyi.",
    "Örnekteki beş seçimi ve sağdaki test aralığını göster. Kullanıcı gruplarını ayrıntı düğmesinden açabilirsin.",
    "src/filmrec/data/split.py, deneyler/bes_film/deney.py içindeki profiles ve deneyler/bes_sirali/bagimsiz.py.",
  ],
  [
    "01:30–02:05",
    "İlk adaylarımızı en yakın komşular yöntemiyle buluyoruz. İki filmi aynı kişiler puanlamışsa puan örüntülerini karşılaştırabiliriz. Ama iki ortak izleyiciden elde edilen benzerliğe ne kadar güvenebiliriz? Formüldeki n ortak izleyici sayısı. Sıfırda yalnız içerik benzerliğini kullanıyoruz. Yüz izleyicide puan katsayısı yarıya, dokuz yüz ortak izleyicide yüzde doksana çıkıyor. İçerik tarafında kalan payı ayrıca dörtte bire indiriyoruz.",
    "Sürgüyü sıfıra, yüze ve dokuz yüze taşı. KNN’nin film çiftleri arasında çalıştığını vurgula.",
    "src/filmrec/models/similarity.py içindeki blend_rows ve deneyler/bes_film/deney.py içindeki HYBRID.",
  ],
  [
    "02:05–02:45",
    "Örnek izleyicimiz Parazit, Büyük Budapeşte Oteli, Dövüş Kulübü, Ruhların Kaçışı ve Baba’yı seçti. Bu filmler Ucuz Roman’a ne kadar benziyor? MiniLM özetleri karşılaştırıyor. LightGCN ise aynı filmleri beğenen kişilerin oluşturduğu ilişkileri öğreniyor. Dört seçim ikinci ölçüde birbirine çok yakın sonuç veriyor. Bu yüzden birden çok özellik kullanıyoruz. Ekrandaki noktaları temel bileşen analiziyle üç boyuta indirdik. Sayısal karşılaştırmayı daima özgün boyutlarda yapıyoruz.",
    "Dövüş Kulübü için iki sekmeyi değiştir. Ardından Parazit’i seç. Haritadaki yakınlık görsel bir yaklaşım.",
    "perde/sahne_verisi.py, perde/iz.cjs ve perde/rank.js.",
  ],
  [
    "02:45–03:25",
    "Turuncu düğümler filmleri, maviler izleyicileri temsil ediyor. İlk adımda filme, onu beğenen kişilerden bilgi geliyor. İkinci adımda aynı kişilerin beğendiği diğer filmlere ulaşıyoruz. Çok fazla bağlantısı olan düğümlerin etkisini dereceyle normalleştiriyoruz. Başlangıç ve üç katmanın ortalaması her film için 64 sayı veriyor. Eğitimde BPR ile beğenilen filmin gözlenmeyen bir örnekten daha yüksek puan almasını hedefledik.",
    "Başlangıçtan üçüncü katmana ilerle. Bu çizge yayılımı gösteren küçük bir örnek.",
    "LightGCN eğitim kaydı, deneyler/bes_sirali/motor.py ve perde/sahne.mjs.",
  ],
  [
    "03:25–04:10",
    "SASRec’i kronolojik puan dizilerinde bir sonraki filmi tahmin etmek için eğittik. Burada ilk Transformer katmanından gerçek dikkat ağırlıklarını görüyorsunuz. Her satır yalnızca o ana kadarki filmlere bakabiliyor. Turuncu satır son konuma ait. Aynı beş filmi ters sırada verince ağırlıkların nasıl değiştiğine bakın. Oysa tıklama sırası izleme sırasını göstermiyor. Beş filmin yüz yirmi farklı dizilişini değerlendirip son durumları ortalıyoruz. Böylece tıklama sırası öneriyi değiştirmiyor.",
    "İkinci dikkat başlığını seçip sırayı ters çevir. Sütunlar konumları gösterir. Ağırlıklar beğeni olasılığı vermez.",
    "perde/sahne_verisi.py, deneyler/bes_sirali/vektor.py ve perde/sasrec.js.",
  ],
  [
    "04:10–04:40",
    "İyi bir sıralayıcı bile havuza hiç girmeyen filmi önerebilir mi? KNN’den elli adayı alıp SASRec’in bulduğu yirmi farklı filmi ekliyoruz. İki kaynağın aynı filmi seçtiği durumda sıradaki yeni filme geçiyoruz. Şimdi bu yetmiş noktayı örnek profil için modelin verdiği sıraya dizelim. İlk satır ilk on adayı gösteriyor.",
    "Adayları sırala düğmesine bas. Bunun son iki sıra dengelenmeden önceki liste olduğunu belirt.",
    "deneyler/bes_sirali/vektor.py, havuz.py, motor.py ve perde/sasrec.js.",
  ],
  [
    "04:40–05:25",
    "Örneğimizde Ucuz Roman birinci sırada. Sıralayıcıya her film için otuz dört özellik verdik. LambdaRank aynı profilin adaylarını karşılaştırırken üst sıralardaki hatalara daha çok ağırlık veriyor. Ağaçta her ayrım bir özelliği eşikle karşılaştırıyor. Turuncu yolu izleyelim. Yaprağa geldiğimizde tek bir katkı elde ediyoruz. İki yüz yirmi ağacın katkısını toplayıp adayları sıralıyoruz. Sadece Ucuz Roman’ın dört SASRec özelliğini ortanca değerlere çekersek film on dokuzunculuğa düşüyor.",
    "Adayı veya ağacı değiştir. Özellik panelini aç. Duyarlılık örneğinde modeli yeniden eğitmediğimizi söyle.",
    "perde/rank.js, perde/iz.cjs ve perde/pilot.js.",
  ],
  [
    "05:25–05:55",
    "İlk sekizimiz yalnızca üç seçimle bağlantılı. Dokuzuncu sıradaki Amelie dördüncü bağlantıyı getiriyor. Parazit dışarıda kalıyor. İlk sekizi koruyup son iki sırada yeni bağlantıları önceliklendirince Köpek Adası kırk dokuzdan dokuza geliyor. Bu kez beş seçim de temsil ediliyor. Bunun karşılığında daha yüksek puanlı bir aday dışarıda kalıyor.",
    "Önce ilk hâli göster. Dengelemeyi aç ve Köpek Adası’nın yeni yerinde dur.",
    "perde/rank.js içindeki lastTwo ve deneyler/lambdarank/denge.py. Örnek listeyi finalde yeniden üret.",
  ],
  [
    "05:55–06:35",
    "Sıralı ağlar ilk deneylerde bazı izleyicilerin erken puanlarını görmüştü. Bu yüzden puan matrisinin dışında kalan ve deney şartlarını sağlayan 209 kişiye ayrıca baktık. Önceki sürüm 38, seçtiğimiz model 56 listede isabet buldu. Aynı grupta net 18 ek liste elde ettik. Doğru filmi üst sıralara koymayı ödüllendiren NDCG de arttı. Aday sayısını ve özellikleri birlikte değiştirdiğimiz için artışın tamamını tek bir modele bağlayamayız.",
    "Hit@10’dan NDCG@10 ve süre sekmesine geç. Süreyi Python motorunun ortanca süresi olarak oku.",
    "deneyler/bes_sirali/bagimsiz.json içindeki stats ve timings. Aynı 209 profil, tabloda toplu kalite ve istek başına Python süresi.",
  ],
  [
    "06:35–07:10",
    "Peki 58 isabete ulaşan HSTU’lu sürümü neden seçmedik? Aynı profillerde dokuz isabet kazandık, yedisini kaybettik. Profilleri çiftler halinde yeniden örneklediğimizde farkın güven aralığı sıfırı içeriyor. Ek fayda belirsiz kaldı. Daha hızlı çalışan tek sıralı ağla ilerledik. Bu sonuç kısa geçmişi olan kullanıcılar için geçerli. Yeni filmlerin başarısını ayrıca ölçmeliyiz.",
    "Güven aralığında sıfırı göster. Zaman varsa yeni filmler düğmesine dokun. Sonra sınıfa dön.",
    "deneyler/bes_sirali/bagimsiz.json içindeki mix_minus.only_sasrec, KARAR.md ve perde/pilot.js.",
  ],
  [
    "07:10–07:40",
    "Sunum sırasında modelleri tekrar eğitmiyoruz. Önceden hesapladığımız film vektörleri ve komşular dosyanın içinde. JavaScript, SASRec’in ortak dizi başlangıçlarını bir kez hesaplıyor ve ağaçlardan geçerek listeyi üretiyor. Python ile tarayıcı çıktısını aynı 209 profilde karşılaştırdık. Bütün listelerde filmler ve sıraları birebir aynı çıktı.",
    "Ön hesaplama ve canlı çıkarım arasında geçiş yap. Buradaki eşleşme iki uygulamanın tutarlılığını ölçüyor.",
    "perde/sasrec.js, perde/rank.js, perde/pilot.js ve perde/SUNUM.md.",
  ],
  [
    "07:40–09:00",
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
<p><strong>Araçlar</strong><br>Kod ve belge hazırlığında Claude Code ve OpenAI Codex kullandık. Kapak ve ilk 12 film çizimini OpenAI görsel üretimiyle hazırladık. Üç boyutlu sahneleri Three.js ve WebGL ile çizdik. Modelden alınan dikkat değerleri ve ağaçlar sabit örnekten gelir. Çizge, çipler ve KNN bağlantıları şematiktir. Yazı tipleri DM Sans ve Instrument Serif.</p>`;
if (typeof module !== "undefined") module.exports = { talk, questions };
