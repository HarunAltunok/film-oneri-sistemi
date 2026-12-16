# Perde’nin öneri mimarileri

[Güncel sırasız değerlendirme](../deneyler/bes_sirali/SIRASIZ.md) 255 kişinin saklı beğenilerini ölçüyor. Aşağıdaki zaman sıralı sonuçlar önceki deneyin kaydıdır.

**Etkin yol** — 5 seçim → en fazla 50 hibrit KNN adayı + 20 farklı SASRec adayı → 34 özellik → 220 ağaçlı LambdaRank → 8+2 → 10 film.

SASRec, beş filmin 120 olası dizilişini değerlendirir. Ortak başlangıçları bir kez hesaplar ve son gizli durumları ortalar. Tıklama sırası sonucu değiştirmez. Adayın SASRec puanı, en yüksek puana göre farkı, seçimlerle en yüksek ve ortalama vektör benzerliği önceki 30 özelliğe eklenir. MiniLM ve LightGCN vektörleri önceden hesaplanmıştır. HSTU tarayıcıya yüklenmez.

**Geniş katalog** — Beş seçimden biri 13.172 filmlik model kapsamının dışındaysa veya on KNN adayı kalmadıysa, 14.529 filmlik katalogda dengeli KNN devreye girer. Ayrı keşif bölümünde son yılların filmleri tahmini içerik etiketleriyle değerlendirilir.

[Güncel tarayıcı ölçümü](PILOT.md) 209 eğitim dışı profilde Python ile aynı 209 listeyi ve 56 isabeti kaydeder. [Model kararı](../deneyler/bes_sirali/KARAR.md) SASRec, HSTU ve önceki sürüm karşılaştırmasını açıklar.

## Önceki 50 adaylı sürümün deneyleri

[Bağımsız doğrulamada](DOGRULAMA.md) 9.527 profilde dengeli KNN %38,19, düz LambdaRank %41,53, 8+2 %41,60, tarayıcıdaki 8+2 %41,62 Hit@10 verdi. Son iki konumu dengelemek, beş seçimin birlikte katkı verdiği liste oranını %31,19’dan %60,69’a çıkardı.

### Beş film seçen yeni kullanıcı

Kullanıcı beş filmi hangi sırayla işaretlerse işaretlesin aynı önerileri alır. İzlediklerini ve seçtiklerini adaylardan çıkarırız. Üç karar birbirinden ayrı ölçülür.

| Aşama | Görevi | Denenen seçenekler |
|---|---|---|
| Aday bulma | Binlerce film arasından kısa bir liste oluşturur. | Hibrit KNN ile 20, 25 veya 50 aday · yalnız LightGCN · 40 KNN ve en fazla 10 ek LightGCN adayı · KNN havuzunu film özetleriyle genişletme |
| Sıralama | Adayların hangi sırayla gösterileceğini belirler. | Popülerlik · ham benzerlik · sabit ağırlıklar · LightGBM LambdaRank |
| Son seçim | Birbirine çok benzeyen tercihler öne çıkarken kalan seçimlere de yer verir. | Tüm liste boyunca azalan ağırlık · sıralamayı koruma · ilk 9 veya ilk 8 filmi koruma |

**Hibrit KNN** izleyicilerin ortak puanlama örüntülerini Tag Genome içerik benzerliğiyle birleştirir. Ortak puanlayan azaldıkça içerik daha etkili olur. Bu kural, izleyici puanı olmayan filmlerin de bağlantı kurabilmesini sağlar.

**LightGCN** kullanıcı ve beğenilen film bağlantılarından film vektörleri öğrenir. İki farklı görevde sınandı. Birinde KNN’nin dışından aday getirir. Diğerinde mevcut adayın seçimlerle yakınlığını LambdaRank’e dört sayı olarak verir.

**LambdaRank** tek tek puan tahmin etmek yerine aynı profilin adaylarını sıralamayı öğrenir. 30 özelliğin 5’i KNN katkıları, 4’ü geçmiş puan istatistikleri, 5’i yıl, dil ve yönetmen bilgisi. Tür, Tag Genome, MiniLM özeti ve LightGCN için en yüksek, ortalama, en düşük ve KNN ağırlıklı benzerlikler kalan 16 özelliği oluşturur. LightGCN’siz sürümde 26 özellik bulunur.

**8+2** ilk sekiz filmi kilitler. Dokuzuncu sırada, ilk sekize henüz katkı vermemiş en çok seçime bağlı adayı alır. Sonra eksikleri yeniden hesaplayıp onuncuyu seçer. Eşitlikte LambdaRank sırası geçerlidir. Örneğin ilk sekiz film beş tercihi de kapsıyorsa liste hiç değişmez. Tek bir öneri birden fazla seçime bağlı olabilir.

## Hangi birleşimler gerçekten ölçüldü?

Aşağıdaki yedi satır aynı 9.483 profilin önceki deneyinden. Hit@10, kişinin daha sonra en az dört puan verdiği filmlerden birini ilk onda bulan listelerin oranıdır. NDCG@10 doğru filmlerin üst sıralara yerleşmesini ödüllendirir.

| Adaylar | Sıralama ve denge | Hit@10 | NDCG@10 | Beş seçimin katkısı |
|---|---|---:|---:|---:|
| 50 KNN | Popülerlik | %27,57 | 0,04919 | %11,21 |
| 50 KNN | Ham benzerlik | %36,66 | 0,07438 | %24,92 |
| 50 KNN | Tüm listeyi dengeleyen KNN | %37,85 | 0,07531 | %56,76 |
| 40 + 10 | %60 KNN ve %40 LightGCN, tüm listeyi dengeleme | %37,49 | 0,07500 | %41,42 |
| 50 KNN | LambdaRank, 26 özellik | %41,67 | 0,08998 | %31,46 |
| 50 KNN | LambdaRank, 30 özellik | %41,50 | 0,08972 | %31,75 |
| 40 + 10 | LambdaRank, 30 özellik | %41,71 | 0,08894 | %30,22 |

Geliştirme aşamasında 50 KNN adayı ve 30 özellikli LambdaRank seçildi. Son testteki küçük farklar LightGCN’in ek faydasını kanıtlamıyor. Ayrı bir deneyde 9.500 profilde yalnız LightGCN %22,92, 50 KNN adayını sabit karma puanla sıralayan yöntem %37,53 isabet sağladı. MiniLM ve TF-IDF’nin sabit metin katkıları da ayrı bir grupta denendi. Bu deneyler farklı kullanıcılar üzerinde yapıldı.

## Geçmişi bilinen kullanıcı

| Model ailesi | Girdi | Nereye oturuyor? |
|---|---|---|
| Popülerlik, User-KNN, Item-KNN, içerik KNN, hibrit KNN | Kullanıcı puanları, ortak izleyiciler veya film özellikleri | Ana filmrec karşılaştırmaları |
| SASRec | Zaman sıralı geçmiş | Sıradaki filmi tahmin eden ayrı model |
| HSTU | Zaman sıralı geçmiş ve olaylar arası süreler | Sıradaki filmi tahmin eden ayrı model |

9.785 profilde doğrulama NDCG@10 ile SASRec seçildi. Test NDCG@10 değerleri SASRec için 0,15232, HSTU için 0,15488 ve klasik Item-KNN için 0,12394. Bu modellerin kullandığı geçmiş, Perde’deki beş bağımsız seçimden daha zengin. Beş film için yapılan ayrı sıralama deneyleri deneyler/bes_sirali dizininde yer alır.

## Kayıtlar

Ana karşılaştırma `reports/evaluate/models.csv`, sıralı deneyler `deneyler/sinir_agi/sonuclar/`, beş seçim deneyleri `deneyler/lambdarank/` içinde. Son iki sıraya ilişkin bağımsız ölçüm ayrı raporda yer alır.
