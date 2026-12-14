# Beş seçimden on öneriye

**Soru** — Bir kişi beş film seçtiğinde ilk dokuz öneriyi koruyup onuncu sırayı
geri planda kalan seçimlere ayırmak, daha sonra beğeneceği filmleri bulmamıza yardımcı olur mu?

## Karar

İlk 20 adayla sınırlı kuralı bir sonraki kullanıcı deneyi için saklıyoruz. Canlı uygulamada sıralama değişmedi.
İkinci grupta beş seçimin de temsil edildiği 1.133 ek profil gördük. En az bir isabet alan profil sayısı
net 25 arttı. Sıralama kalitesindeki küçük artışın belirsizliği sıfırı içeriyor.

| İkinci grup, 9.539 profil | Hibrit KNN | İlk 20 kuralı |
|---|---:|---:|
| Beş seçimi de temsil edilen profil | 2.469 (%25,88) | 3.602 (%37,76) |
| Ortalama temsil edilen seçim | 3,66 | 3,99 |
| En az bir isabet (Hit@10) | 3.506 (%36,75) | 3.531 (%37,02) |
| Recall@10 | %6,95 | %6,99 |
| NDCG@10 | 0,07651 | 0,07670 |

2.733 listenin 10. filmi değişti. Yeni filmin ilk sıralamadaki ortanca konumu 14.
70 profil ilk isabetini kazandı, 45 profil tek isabetini kaybetti. Toplam isabet sayısı ise 16 arttı
(117 kazanım, 101 kayıp). Bu iki ölçüm farklıdır. İkinci bir isabet Hit@10 değerini değiştirmez.

Kullanıcı bazında eşleşik bootstrap ile %95 güven aralıkları (1.000 tekrar, tohum 42)

- Hit@10 farkı +0,262 yüzde puan, aralık [+0,063, +0,472] yüzde puan.
- NDCG@10 farkı +0,000189, aralık [−0,000072, +0,000457].

Aralıklar her ölçüt için ayrı hesaplandı. Çoklu karşılaştırma düzeltmesi uygulanmadı.

## Kural ve ilk karşılaştırma

Bir seçimin en az bir önerinin skoruna pozitif katkısı varsa o seçimi temsil edilmiş sayıyoruz.
Açıklama kartında yalnızca en yüksek katkılar gösterilse de burada tüm katkıları sayıyoruz.
Küçük bir katkı da sayıldığı için bu ölçüm, farklı zevklerin keşfedildiğini veya kullanıcı memnuniyetini kanıtlamaz.

İlk dokuz öneride temsil edilmeyen seçimleri buluyoruz. Bunların en çoğuna bağlı adayı 10. sıraya alıyoruz.
Mevcut 10. film de aday. Eşitlikte önce model skoru yüksek olan, sonra küçük film kimliği kazanıyor.

| İlk grup, 9.530 profil | Beşi de temsil edildi | Hit@10 | NDCG@10 |
|---|---:|---:|---:|
| Hibrit KNN | %25,72 | %35,96 | 0,07412 |
| 10. sıradan itibaren tüm pozitif adaylar | %69,63 | %36,35 | 0,07409 |
| Yalnızca 10–20. sıralar | %37,60 | %36,32 | 0,07449 |
| 10. filmin skorunun en az %90'ını alan adaylar | %31,96 | %36,30 | 0,07443 |

İlk grupta NDCG@10 ortalaması en yüksek olan ilk 20 kuralını seçtik. İkinci grupta yalnızca bu kuralı
başlangıç yöntemiyle karşılaştırdık. Önceki dört filmlik sunum örneğinde 73. sıradaki Dehşet Kapanı
serbest kural ile yükseliyordu. İlk 20 kuralı o örnekte Baba'yı koruyor.

## Deney düzeni ve sınırlar

1. İlk grup projenin 10.000 değerlendirme kullanıcısı. İkinci grubu kalan kullanıcılardan, tohum 42 ile
   tekrarsız seçtik. Her grup için grafı ayrı kurduk. O gruptaki hiçbir kişinin puanı o grafın yapımına girmedi.
   Diğer 152.242 kişinin yalnızca eğitim ve doğrulama puanlarını kullandık. İki graf büyük ölçüde aynı veriyi kullanır.
2. Sabit 13.172 MovieLens filmi, Tag Genome ve projenin hibrit ayarlarını kullandık (k=50, λ=100, γ=0,25).
   Tüm puanlarla oluşturulmuş web paketi ve 2020 sonrası TMDB rafı bu deneyin dışında.
3. Kişinin test öncesi 4 ve üstü puanladığı son beş filmi eşit ağırlıklı seçim saydık. Eşzamanlı puanlarda
   film kimliği sırasını kullandık. Skorda zaman ağırlığı yok. Testte, geçmişteki son puan zamanından kesinlikle
   sonra verilen 4+ puanlar hedef oldu. Beş seçim ve en az bir hedef koşulunu sağlayan kişiler ölçüldü.
4. Ana senaryoda yalnızca seçilen beş film önerilerden çıkarıldı (`only_selected_hidden`). Ek kontrolde
   daha önce puanlanan tüm filmleri dışarıda bıraktık (`all_past_hidden`). Bu kontrolde ikinci grupta
   Hit@10 %44,32'den %44,65'e çıktı. İki senaryoda da skor yalnızca beş seçime dayanıyor.
5. Bu, kişiye göre zaman ayrımı kullanan çevrimdışı bir simülasyon. Katalog filtresi ve Genome sabit.
   Tüm kullanıcılar için ortak bir tarih kesimi yok. Puan zamanı izleme zamanından farklı olabilir.
   Ana proje raporundaki tam geçmiş skorlarıyla sayısal olarak doğrudan karşılaştırılamaz.

## Tekrar üretim

Hazır yerel veri bölümleri ve kurulu `filmrec` ortamıyla proje kökünden çalışır.
Yalnızca bu klasördeki `sonuclar.json` dosyasını günceller. GPU veya ağ bağlantısı gerekmez.

```sh
.venv/bin/python -B deneyler/bes_film/deney.py
.venv/bin/python -B -m pytest -p no:cacheprovider -q deneyler/bes_film
```
