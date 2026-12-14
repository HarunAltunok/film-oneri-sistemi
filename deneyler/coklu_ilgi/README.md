# Beş filmde farklı ilgi alanları

Bir kişi beş film seçtiğinde, ilk 10 önerinin aynı iki seçimin çevresinde toplanmasını nasıl önleriz?
Bu deney, kullanıcıdan ek bilgi istemeden ilk 20 adayı yeniden sıralıyor. Ana uygulama ve model paketi değişmiyor.

## Bulgular

Yeni doğrulama grubundaki 9.490 kişi için sonuçlar aşağıda. İlk 10'da daha sonra 4 veya üstü
puan verilen en az bir film bulunursa bunu bir isabetli liste sayıyoruz.

| Yöntem | İsabetli liste | NDCG@10 | Recall@10 | Beş seçim de katkı verdi | Her gruba yer verildi¹ |
|---|---:|---:|---:|---:|---:|
| Hibrit KNN | 3.508 (%36,97) | 0,07631 | %6,84 | %24,76 | %10,96 |
| Sadece 10. sırayı değiştir | 3.553 (%37,44) | 0,07668 | %6,92 | %36,27 | %13,90 |
| Tag Genome ile grupları dengele | 3.596 (%37,89) | 0,07709 | %6,96 | %36,15 | **%20,41** |
| Seçilen filmleri tek tek dengele | **3.631 (%38,26)** | **0,07738** | **%7,01** | **%37,79** | %19,83 |

¹ Birden çok grubu olan 9.304 profil içinde her grubun en az bir önerinin skoruna en büyük katkıyı
verdiği profillerin oranı (`all_groups_multi_only`). Grup etiketleri aynı Genome yöntemiyle
hesaplandığından bu ölçüt gruplu yöntemi kayırabilir. Beş seçim ölçütünde ise herhangi bir pozitif
katkı yeterli. İkisi de gerçek kullanıcı memnuniyetinin ölçüsü değil.

Tek tek dengeleme hibrit yönteme göre net 123, gruplu yönteme göre net 35 ek isabetli liste verdi.
Gruplu yöntem ile tek tek dengeleme arasındaki NDCG@10 farkı −0,000287. Eşleşik bootstrap
%95 aralığı [−0,000768, +0,000175]. Sıralama kalitesinde kesin bir kazanan ilan etmek için kanıt zayıf.
Basit yöntemi yeni deneylerde karşılaştırma noktası olarak koruyalım.

## Gruplama ve sıralama

1. Her etiketten, o etiketin Genome verisi bulunan 13.170 filmdeki ortalamasını çıkarıp film
   vektörlerini birim uzunluğa getiriyoruz. Beş filmi kimliğe göre sıralıyoruz. Bu işlem tıklama
   sırasının sonucu etkilemesini engelliyor.
2. İki grup arasındaki ortalama kosinüs benzerliği en az 0,50 ise en yakın grupları birleştiriyoruz.
   Ardından her filmin her grup merkeziyle benzerliğinden 0,25 çıkarıyoruz. Pozitif kısmın karesini
   alıp satır toplamına bölüyoruz. Böylece bir film birden çok grupta ağırlık alabiliyor. Ağırlık
   toplamı sıfırsa kendi grubunu kullanıyoruz. Etiketi eksik iki film ayrı ayrı tekil kalıyor.
3. Hibrit KNN'nin ilk 20 adayı sabit. Her adayın beş seçimden aldığı pozitif katkıları toplamına
   bölüyoruz. Tekil yöntemde bu beş payı kullanıyoruz. Gruplu yöntemde payları üyeliklerle çarparak
   gruplara dağıtıyoruz. İki yöntemde de aday üretiminde aynı hibrit model var.
4. İlk film sabit. Sonraki her seçimde adayın her gruptan gelen katkısını
   `(1 + grubun o ana kadar aldığı toplam pay) ^ α` değerine bölüp topluyoruz. En yüksek yeni
   skoru alan film listeye giriyor. Zaten seçilenler tekrar giremiyor. Eşitlikte özgün sıra korunuyor.
5. Önceki deneydeki `ilk_20` kuralı ilk dokuzu koruyarak sadece 10. filmi değiştirebiliyor.
   İki yeni yöntem ilk sıradan sonraki dokuz konumu yeniden değerlendirebiliyor. Bu nedenle
   gruplamanın ek katkısını ölçmek için en uygun karşılaştırma tekil yöntem.

## Örnek

Ratatouille ve WALL·E bir grupta, Shutter Island, Inception ve Interstellar diğer grupta birleşiyor.
WALL·E'nin ağırlıkları yaklaşık %87 ve %13. Bunlar üyelik payı, beğenme olasılığı değil.
Gruplu sıralamada How to Train Your Dragon 14. sıradan 8. sıraya, Inside Out 15. sıradan
10. sıraya geliyor. Örnek deney grafından üretiliyor. Tam listeler JSON içindeki `example` alanında.

## Kontroller ve sınırlar

- Geliştirme için önceki deneyin ilk 10.000 kişisini kullandık. Doğrulama için önceki iki grupta
  yer almayan 10.000 kişiyi tohum 463 ile ayırdık. Bu deneydeki iki grubun da puanları eğitimden çıktı.
  Tek ortak graf 142.242 kişinin 17.320.843 eğitim ve doğrulama puanından kuruldu. Test puanları
  komşu hesabına girmedi. Önceki deneydeki graf farklıydı. Yöntemler burada aynı graf üzerinde tekrar ölçüldü.
- Geçmişte en son 4+ puan alan beş filmi eşit ağırlıkta kullandık. Hedefler son geçmiş puanından
  kesinlikle sonra 4+ puan alan test filmleri. En az beş seçimi ve bir hedefi bulunan 9.530 geliştirme
  profili ile 9.490 doğrulama profili kaldı. Gruplar kişiye göre kronolojik, ortak bir tarih sınırı yok.
- Her iki yöntem için geliştirmede α = 0,15 / 0,35 / 0,65 arasından NDCG@10 ile 0,65 seçildi.
  Aralığın en yüksek değeri kazandı. Bu sonuç daha yüksek değerler hakkında bilgi vermiyor.
- Ana deneyde yalnızca beş seçimi listeden çıkardık. Tüm geçmişi dışarıda tutan ek kontrolde de
  Hit@10 sıralaması aynı kaldı. Tekil %46,40, gruplu %46,26, önceki kural %45,75 ve hibrit %45,07.
- JSON'da kullanıcıya göre eşleşik, 1.000 tekrarlı bootstrap aralıkları her karşılaştırma için ayrı
  verildi. Çoklu karşılaştırma düzeltmesi yok. Sıfırın dışındaki aralıklar da bu kapsamda yorumlanmalı.
- Ölçüm 13.172 MovieLens filmiyle sınırlı. Katalog filtresi ve topluluk etiketleri sabit. 2020
  sonrası TMDB rafı, gerçek izleme zamanı, olumsuz tercihler ve canlı kullanıcı geri bildirimi bu deneyin dışında.

## Tekrar üretim

Proje kökünden, yerel veri ve kurulu `filmrec` ortamıyla çalışır. Ağ veya GPU gerekmez.
Deney yalnızca kendi `sonuclar.json` dosyasını günceller.

```sh
.venv/bin/python -B -m deneyler.coklu_ilgi.olcum
.venv/bin/python -B -m pytest -p no:cacheprovider -q deneyler/coklu_ilgi
```
