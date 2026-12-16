# Perde beş favoriden başka beğenileri bulabiliyor mu?

MovieLens 25M üzerinde, eğitim puan matrisinde yer almayan 255 kişiyle ölçtük. Mevcut Perde, 2.550 beşli denemesinin 1.465’inde ilk ona en az bir saklı beğeni getirdi. Önceki sürüm aynı denemelerde 1.361 isabet buldu.

## Neden zaman sırasını kaldırdık?

Aynı kullanıcının eğitim kayıtlarında ardışık iki puan arasındaki medyan süre 9 saniye. 17.706.279 geçişin 3.295.435’inde zaman damgaları aynı. Eşitliklerde film kimliği sırayı belirliyor. Puanlama zamanından izleme sırasını çıkaramıyoruz. Bu sınırlamayı [Woolridge, Wilner ve Glick](https://ceur-ws.org/Vol-2955/paper8.pdf) ile [Hidasi ve Czapp](https://hidasi.eu/assets/pdf/eval_flaws_recsys23.pdf) da tartışıyor.

## Ölçüm

- Ham veride eğitim matrisi dışında kalan 299 kişinin 298’i katalogla eşleşti. 255 kişi en az altı farklı filme 5 üzerinden en az 4 puan vermişti.
- Her kişiden en az dört yıldız verdiği beş filmi eşit olasılıkla ve tekrarsız seçtik. Diğer tüm 4+ filmleri sakladık. Ortalama 6,58 hedef var. Beş girdi filmi önerilerden çıkarıldı. Katalog 13.172 film.
- Tarih sütununu okumadık. Aynı kişiye ait filmleri kimliğe göre düzenleyip sabit tohumla örnekledik. SASRec ve HSTU aynı beşlinin 120 dizilişini ortalıyor. HSTU’ya bütün süre farkları sıfır veriliyor.
- Her kişi için 10 çekiliş yaptık. Aynı beşli tekrarlanabilir. Tohumlar 90463–90472, kullanıcı kimliğiyle birlikte kullanılıyor. Her sürüm aynı seçimleri ve hedefleri görüyor.
- Hit@10, en az bir saklı beğeninin ilk onda bulunduğu denemelerin oranı. NDCG@10 üst sıraları ödüllendirir. Recall@10 saklı beğenilerin ne kadarını geri bulduğumuzu gösterir. Kişi başına ortalama alıp 255 kişiyi eşit ağırlıkla değerlendirdik.

| Sürüm | Hit@10 | NDCG@10 | Recall@10 |
|---|---:|---:|---:|
| Önceki Perde, 50 KNN adayı ve sıralayıcı | %53,37 | 0,1470 | %14,82 |
| SASRec tek başına | %54,75 | 0,1507 | %15,76 |
| HSTU tek başına | %55,49 | 0,1530 | %16,11 |
| **Perde, 50 KNN + 20 SASRec ve sıralayıcı** | **%57,45** | **0,1612** | **%16,65** |
| 50 KNN + 10 SASRec + 10 HSTU ve sıralayıcı | %58,63 | 0,1638 | %17,36 |

## Karar ve sınırlar

Perde’nin 70 adaylık havuzuna 2.116 denemede hedef girdi. Bunların 1.465’inde ilk ona ulaştı. Önceki sürüme göre Hit@10 farkı +4,08 yüzde puan. Kişi bazında eşleşik 5.000 bootstrap tekrarıyla %95 güven aralığı +1,53 ile +6,78 puan. Hem havuz hem özellikler hem de sıralayıcı değiştiği için farkı yalnızca SASRec’e atfedemeyiz.

HSTU’lu sürümün mevcut Perde’ye göre Hit@10 farkı +1,18 puan (%95 aralık −0,24 ile +2,59). NDCG@10 farkının aralığı da sıfırı içeriyor. Recall@10 farkı +0,70 puan (%95 aralık +0,23 ile +1,17). Aralıklar ölçüt başına hesaplandı. Çoklu karşılaştırma düzeltmesi yapılmadı. Mevcut mimariyi koruduk.

Tekil Python ve tarayıcı çağrıları ilk çekilişte 255/255 aynı sıralamayı üretti. Bu kontrol 10 çekilişin toplu deneyinden ayrı yapıldı.

Ağlar geçmişte kronolojik puan dizileriyle eğitildi. Mevcut ağırlıkların seçimi ve LambdaRank eğitimi eski protokole dayanıyor. Yeni değerlendirme bu modelleri dondurarak beş favoriden başka beğenilerin bulunmasını ölçüyor. Kullanıcılar kısa geçmişli, aynı MovieLens kaynağından ve önceki analizlerle kısmen örtüşüyor. Bu deney gerçek izleme sırasını, yeni filmlerden alınacak keyfi veya canlı kullanıcı memnuniyetini ölçmüyor. Eski 209 kişilik deneyin hedefleri ve katılım koşulları farklı. İki oranın farkı model gelişimi olarak yorumlanamaz.

## Yeniden üretim

[Ham toplu sonuçlar](sirasiz.json) model dosyalarının SHA-256 özetlerini de içeriyor. Eski sonuçlar bagimsiz.json içinde korunur. BASE, KNN ve LightGCN grafı ile önceki lambda_gcn.txt sıralayıcısını içeren doğrulanmış dizin. MODELS, only_sasrec.txt ve mix70.txt dosyalarının bulunduğu dizin. Eğitim gerekmez.

```sh
python -m deneyler.bes_sirali.bagimsiz "$BASE" "$MODELS" deneyler/bes_sirali
```
