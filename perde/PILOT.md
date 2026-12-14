# Perde · Tarayıcı doğrulaması

14 Aralık 2026

Bu sürümde beş filmden on öneri üreten 50 KNN + 20 SASRec motoru tek HTML içinde çalışıyor. Bir filmi açınca **Neden bu film?** panelinden **Sıralamayı ne etkiledi?** bölümüne ulaşılabilir.

## Ne ölçtük?

| Kontrol | Sonuç |
|---|---|
| Eğitim matrisinde yer almayan, değerlendirmeye uygun MovieLens profilleri | 209 |
| Python ve Chrome’da aynı sırada dönen ilk on | 209 / 209 |
| İlk onda gelecekteki yüksek puanlarından en az biri bulunan profiller | 56 / 209 (%26,79) |
| Tek profil çağrılarında NDCG@10 | 0,09403 |
| Chrome’da yerel dosyanın açılmasından ilk filmlerin görünmesine kadar | 541 ms |
| Chrome’da ana listenin hesaplanması ve açıklama analizi, profil başına ortalama | 56,2 ms |
| Ek rastgele deneme | 200 seçim grubunda on farklı öneri, seçilenlerle çakışma yok |
| Çevrimdışı ekran kontrolleri | 320, 390, 768 ve 1365 piksel |
| Python testleri | 78 geçti. PyTorch seyrek CSR desteği için bir uyarı verdi. |

Süreler bu bilgisayardaki tek Chrome koşusuna ait. Öneri süresi ilk yüklemeyi, afişleri, keşif şeridini ve ekranı çizmeyi kapsamıyor. 89.576.762 baytlık dosya ağ üzerinden dağıtım için optimize edilmedi. PyTorch ve LightGBM sayfayı hazırlamak için kullanılıyor. Tarayıcıda Python veya sunucu gerekmiyor.

**Eşleşme ile isabet farklı ölçüler.** İlk kontrol, iki uygulamanın aynı sıralamayı verdiğini gösteriyor. İkinci ölçü, kullanıcının sonraki dönemde en az 4 puan verdiği bir filmi bulup bulamadığımızı gösteriyor. Kısa geçmişi olan 209 profil seçilmiş bir gruptur. Bu grup daha önce model karşılaştırmasında da kullanıldı. Canlı kullanıcı memnuniyeti ölçülmedi.

İlk tarayıcı karşılaştırmasında beş liste farklıydı. Python motoru SASRec puanını katalog ve adaylar için ayrı ayrı hesaplarken çok küçük yuvarlama farkları oluşuyordu. Birinci adayın en yüksek puana uzaklığı bile sıfırdan sapabiliyordu. Artık hem puan hem fark aynı katalog çarpımından geliyor. Eğitim, model dosyaları ve eski deney raporları korunuyor. Önceki toplu deneyin NDCG@10 değeri 0,09422 idi.

## Kullanıcının göreceği değişiklikler

- **Neden bu film?** Adayın hangi yöntemle bulunduğunu ve seçimlerin KNN puanındaki paylarını gösterir. Yüzdeler beğenme olasılığı olarak yorumlanamaz. Bir KNN bağlantısı yoksa yüzdeler gösterilmez.
- **Sıralamayı ne etkiledi?** Her özellik grubunun değerlerini ayrı ayrı o aday havuzundaki sütun medyanlarına çeker. Diğer filmlerin puanlarını sabit tutarak sıralayıcıyı yeniden çalıştırır. En büyük sıra kaybını gösterir. Hiç kayıp yoksa bunu belirtir. Bu bir duyarlılık kontrolüdür. Nedensellik göstermez. Son iki sıradaki dengeleme bundan sonra uygulanır.
- **Son yıllardan keşifler** bölümünde 2020–2026 dönemindeki 1.357 filmden en fazla beş öneri gösterilir. Tahmini içerik etiketlerinin beş seçime olan en yüksek kosinüs benzerliği kullanılır. Seçilenler, izlenenler ve ilk ondakiler elenir. Keşiflerin isabeti bu tarihsel veriyle ölçülmedi.
- **Yanıtlarım** bölümünde aynı sıralı liste ve öneri yöntemi için tek oy saklanır. Aynı seçeneğe tekrar dokunmak oyu kaldırır. Liste numaraları ve oy bu tarayıcıda tutulur. Özet dosyasında yöntem başına yalnızca Evet, Kararsızım ve Hayır sayıları bulunur. Yanıt silme, geri alma ve JSON dışa aktarma denendi.

## Gerçek kullanıcı denemesi

Katılımcı beş favorisini kendisi seçer. Önce ilk on filmi inceler, isterse listede izlemek istediği bir film olup olmadığını yanıtlar. Paylaşmak isterse Yanıtlarım ekranından özeti indirir. Uygulama yanıtları göndermez. Aynı cihazı farklı kişiler kullanıyorsa ayrı tarayıcı profilleri kullanılmalı. Aynı kişiden gelen birden çok liste, birden çok kişi olarak sayılmamalı.

İlk değerlendirmede her yöntem için Evet sayısını tüm yanıtların sayısına bölüp üç yanıt sayısını da birlikte raporlayın. KNN yoluna yeni film seçenler de girdiğinden iki grubun farkı doğrudan model etkisini göstermez. Gerçek izleme davranışını ve öneri sonrası memnuniyeti bu soru tek başına ölçmez.
