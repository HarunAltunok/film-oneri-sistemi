# Perde · Son iki sırayı dengeleme deneyi

14 Aralık 2026 · 9.527 uygun profil · 50 aday · 10 öneri

**Karar** — 8+2 kuralı önceden koyduğumuz eşikleri geçti. Beş seçimin birden önerilere katkı verdiği profil oranı yaklaşık iki katına çıktı. Düz LambdaRank’e göre daha çok isabet sağladığına dair kesin kanıt yok.

| Yöntem | İsabetli liste | Hit@10 | NDCG@10 | Recall@10 | Beş seçim de katkı verdi |
|---|---:|---:|---:|---:|---:|
| Dengeli hibrit KNN | 3.638 | %38,19 | 0,07703 | %7,09 | %56,90 |
| LambdaRank | 3.957 | %41,53 | 0,08978 | %8,09 | %31,19 |
| LambdaRank ve 8+2 | 3.963 | %41,60 | 0,08957 | %8,11 | %60,69 |
| Perde’de çalışan 8+2 | 3.965 | %41,62 | 0,08957 | %8,11 | %60,69 |

Son satır aynı yöntem ve aynı kullanıcılarla yapılan uygulama kontrolüdür. Sayısal farkın kaynağı aşağıda açıklanıyor. KNN referansı da aynı eğitim grubunda yeniden kuruldu. Bu sayılar eski ve yeni HTML dosyalarının canlı A/B testi değildir.

## 9. ve 10. sırada ne değişti?

İlk sekize hiç dokunulmadı. 4.615 listede son iki konumdan en az biri değişti. Farklı önerilen film sayısı 4.025’ten 4.343’e çıktı. Beş seçim katkısı, seçilen her filmin en az bir öneriye pozitif KNN bağlantısı bulunmasıdır. Tek öneri birden fazla seçime bağlanabilir. Bu oran kullanıcı memnuniyetini veya beş farklı zevki ölçmez.

Örneğin Oyuncak Hikayesi, Jumanji, Daha Hınzır İki Adam, Bir Oh Desem ve Gelinin Babası 2 seçildiğinde Aslan Kral 10. sıradan 9. sıraya yükseldi. Oyuncak Hikayesi ile bağlantısı vardı. Bir Oh Desem ile bağlantılı İlk Eşler Kulübü 10. sıraya geldi. Ratatuy, VOL-İ, Zindan Adası, Başlangıç ve Yıldızlararası örneğinde ise sıralama aynı kaldı.

## Belirsizlik ve karar

8+2 ile düz LambdaRank arasındaki farklar için 1.000 tekrarlı eşleşik kullanıcı bootstrap yöntemi kullanıldı. Aralıklar her ölçüt için ayrı hesaplandı. Sınırlar bu ürün deneyi için sonuçları görmeden seçildi.

| Ölçüt | Fark | %95 güven aralığı | Kabul için alt sınır |
|---|---:|---:|---:|
| Beş seçimin katkısı | +29,51 yüzde puan | +28,67 ile +30,40 | 0’ın üstü |
| Hit@10 | +0,06 yüzde puan | −0,21 ile +0,34 | −1 yüzde puanın üstü |
| NDCG@10 | −0,000206 | −0,000515 ile +0,000105 | −0,0015’in üstü |

Düz LambdaRank’e göre 89 kullanıcı isabet kazandı, 83 kullanıcı kaybetti. Dengeli KNN’ye göre 1.033 kazanım ve 708 kayıp var. KNN’ye göre Hit@10 farkı +3,41 yüzde puan [%95 aralık +2,54 ile +4,30], NDCG@10 farkı +0,01254 [+0,01058 ile +0,01438]. İki alt sınır da pozitif.

## Kullanıcılar ve eğitim

Önceki yedi gruba hiç girmeyen 10.000 kişi 80463 tohumu ile ayrıldı. Bu kişiler önceki modelin grafında bulunabildiğinden yeni KNN ve LightGCN grafı kuruldu. Graf için 112.242 kişinin 13.656.150 geçmiş puanı, LightGCN için bu puanlardan 4 ve üstü olan 6.946.362 bağlantı kullanıldı. Eğitim üç tur sürdü. Sıralama için 30.000, geliştirme için 10.000 ayrı kullanıcı vardı. Sıralamada öğretici çift içeren 19.769 profil ve 988.450 aday satırı kullanıldı. Önceki seçim korundu. 50 KNN adayı, 30 özellik, 220 ağaç ve 8+2 kuralı bu yeni grupta ayarlanmadı.

Kişinin geçmişte en az dört puan verdiği son beş film sırasız girdi oldu. Kişinin geçmiş bitişinden kesinlikle sonra en az dört puan verdiği filmler hedef sayıldı. Yeterli girdi ve en az bir hedefi olan 9.527 kişi değerlendirildi. İlk onda en az bir hedef varsa liste isabetli sayıldı. NDCG@10 doğru filmlerin yukarıda olmasını ödüllendiriyor. İlk 50’de hiç hedef olmayan 2.890 profil de değerlendirmeye dahil. Kronoloji kişi bazında. Katalog ve etiketler bugünkü bilgileri içerebilir. Gelecekte puanlanmayan filmler hakkında gerçek tercihi bilmiyoruz.

## Perde uygulaması

- 8 bitlik deneme Hit@10’da %40,75, NDCG@10’da 0,08694 verdi ve kabul sınırını geçemedi. Dağıtılan yerel HTML, vektörleri özgün float32 hassasiyetinde kullanır.
- JavaScript çarpımları çift duyarlılıkla toplar. Python deneyindeki matris işlemiyle karşılaştırıldığında 9.499 liste tamamen eşleşti, 28 listede en az bir sıra farklıydı. Aynı aritmetikle çalışan Python kontrolü ve gerçek Chrome çıktısı 9.527 listenin tamamında aynıydı. Tarayıcıda ilk 10’un hesaplanması tek yerel koşuda ortalama 0,90 ms sürdü. Dosya açma ve çizim süresi hariçtir.
- Arama, seçim sırası, değiştirme, izledim, geri alma, liste ve yerel kayıt akışları Chrome’da 320, 390, 768 ve 1365 pikselde, görsel istekleri engellenerek kontrol edildi.
- LambdaRank 13.172 film kapsamındadır. Kapsam dışında bir seçim varsa veya filtrelerden sonra on aday bulunamazsa 14.529 filmlik önceki KNN çalışır. Ek 1.357 filmin her birini aynı dört filmle deneyince eski HTML’nin sıralaması korundu. Bu karma profiller bağımsız isabet ölçümünün dışındadır.
- 9.527 profilin tamamı elli aday aldı. Uygulamada izlenenleri gizlemek adayları değiştirebilir. Kullanıcıların doğrudan yaptığı seçimlerin etkisi ayrıca canlı kullanımda ölçülmelidir.
