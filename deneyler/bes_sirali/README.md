# SASRec ve HSTU ile beş sırasız seçim

[Güncel sırasız değerlendirme](SIRASIZ.md) 255 kişinin saklı beğenilerini ölçüyor. Aşağıdaki zaman sıralı sonuçlar önceki deneyin kaydıdır.

14 Aralık 2026 · Yerel Perde deneyi · 13.172 MovieLens filmi

## Güncel seçim

Yerel motor [50 KNN + 20 SASRec](KARAR.md) kullanıyor. Aşağıdaki sonuçlar seçimden önceki karşılaştırma deneyine aittir.

## Deney sonucu

Geliştirme grubunda NDCG@10 ile seçilen düzen, ilk 50 hibrit KNN adayını korudu. SASRec ve HSTU sırayla 10’ar farklı film ekledi. LambdaRank 38 özellikle sıraladı. 8+2 ilk sekiz filmi korudu, eksik seçimler için son iki konumu kullandı.

| 9.523 profil | İsabetli liste | Hit@10 | NDCG@10 | Beş seçim de katkı verdi |
|---|---:|---:|---:|---:|
| Mevcut Perde | 3.869 | %40,63 | 0,08668 | %60,75 |
| Yalnız SASRec | 4.250 | %44,63 | 0,10409 | %27,63 |
| Yalnız HSTU | 3.683 | %38,67 | 0,08274 | %21,84 |
| 50 KNN, SASRec özellikleri | 4.200 | %44,10 | 0,10355 | %60,85 |
| 50 KNN, HSTU özellikleri | 4.082 | %42,86 | 0,09513 | %60,85 |
| 50 KNN, iki ağın özellikleri | 4.168 | %43,77 | 0,10300 | %60,84 |
| 70 KNN, Perde özellikleri | 3.915 | %41,11 | 0,08669 | %68,86 |
| 70 KNN, iki ağın özellikleri | 4.265 | %44,79 | 0,10580 | %68,96 |
| 50 KNN + 10 SASRec + 10 HSTU, iki ağın özellikleri | 4.461 | %46,84 | 0,11405 | %70,43 |

Hit@10, kişinin daha sonra en az dört puan verdiği filmlerden en az birini ilk onda bulma oranı. NDCG@10 doğru filmleri yukarıda sıralamayı ödüllendiriyor. Beş seçim katkısı, her seçimin en az bir öneriye pozitif KNN bağlantısı olması. Bu gösterge diğer ağların KNN dışında öğrendiği ilişkileri kapsamıyor.

- **Ana fark.** 1.345 profil isabet kazandı, 753 profil kaybetti. Net +592 liste. Hit@10 farkı +6,22 yüzde puan [%95 aralık +5,33 ile +7,16]. NDCG@10 farkı +0,02737 [+0,02463 ile +0,03004]. Göreli NDCG artışı %31,58. Yuvarlamalar ham değerler üzerinden ayrı ayrı yapıldı.
- **Aday etkisi.** 70 KNN adaylı ve iki ağ özellikli sürümden karma 70’e geçince isabet +2,06 yüzde puan [+1,26 ile +2,79] arttı. Her iki durumda da sıralayıcı kendi havuzuyla eğitildi. Hedef içeren aday havuzu oranı %74,63’ten %80,46’ya çıktı.
- **Ek kontrol.** Ana ölçümden sonra, 20 ek adayın tamamını tek ağın getirdiği ve yalnız o ağın ek özelliklerini kullanan sürümler eğitildi. SASRec ile 4.455 isabet (%46,78), HSTU ile 4.227 (%44,39) bulundu. Karma sistemin SASRec’li sürümden farkı +6 liste, +0,06 yüzde puan [−0,56 ile +0,72]. NDCG farkı +0,00021 [−0,00122 ile +0,00162]. HSTU’nun ek faydası belirsiz. Bu karşılaştırma keşif amaçlıdır.
- **Önceki grup.** Perde’nin önceki 9.527 listesinin tamamı yerel kontrol dosyasıyla eşleşti. Karma sistemin isabeti %41,62’den %47,49’a, NDCG@10 değeri 0,08957’den 0,11504’e çıktı. Ek 20 adayı yalnız SASRec’ten getirince isabet %47,21, NDCG@10 0,11575 oldu.

## Deney düzeni ve sınırlar

1. Ahmet’in 1e5a3c2 sürümündeki iki modeli yeniden eğitmeden kullandık. Eğitim sırasında her iki ağ tüm uygun kullanıcıların fit dönemindeki puanlama dizilerini gördü. Hedeflere ait test puanları ağ eğitimine girmedi. Kullanıcı kimliği, geçmişin geri kalanı veya gerçek tarihler çıkarıma verilmedi.
2. Kişinin fit ve val geçmişindeki son beş 4+ puanlı filmi sırasız kullandık. Test hedefleri geçmişin sonundan kesinlikle sonra verilen 4+ puanlar. Yalnız seçili beş film elendi. En az bir hedef arandı. Adaylarda hedef bulunmayan profiller de ölçüme girdi.
3. Her iki ağda beş filmin 120 olası dizilişinin ham skorlarının ortalamasını aldık. SASRec’te 200 konumun son beşi korundu. HSTU’da süreler bilinmediğinden farkları sıfır kabul ettik. Bu, aynı anda puanlanmış gibi davranır. Çıktı doğrusal olduğu için gizli durum ortalamasından tek katalog çarpımı yeterli. Kısaltılmış çıkarım, doldurulmuş özgün ağlarla denetlendi.
4. Ağ başına dört özellik eklendi. Bunlar ortalama ham skor, en yüksek uygun skora fark, film vektörlerinin beş tercihle en yüksek ve ortalama kosinüs benzerlikleri. LambdaRank her havuzda aynı 220 ağaçlı ayarlarla eğitildi. Tek başına ağlar ham skorlarıyla sıralandı. KNN aday sınırları üst sınırdır. Yeni grupta bir profil 48 KNN adayı alabildi.
5. Perde grafı ve referans sıralayıcı korundu. Sıralama eğitimi 28.559 uygun profil, geliştirme 9.519 profil. Beş sinir ağı destekli ana sıralayıcıdan geliştirme NDCG@10 ile seçim yapıldı. 90463 tohumlu ana test daha önceki sekiz grubun dışında. Bu grubun fit ve val geçmişi mevcut KNN ve LightGCN grafında yer alıyor. Önceki 9.527 kişi bu grafın dışındaydı. İki grubun da fit dönemi SASRec ve HSTU eğitimine girdi. Tamamen yeni kullanıcı başarısı ve canlı memnuniyet ölçülmedi.
6. Beş filmin tamamına ağların eğitim döneminden sonra puan veren 3.379 ana test profilinde Hit@10 %49,16’dan %53,74’e çıktı. Fark +4,59 yüzde puan [+3,05 ile +6,16]. Bu kişiler yine eski geçmişleriyle eğitimde yer aldı. Aralıklar her ölçüt için ayrı, kullanıcı bazında eşleşik 1.000 bootstrap tekrarıyla hesaplandı. İkincil ölçütler için çoklu karşılaştırma düzeltmesi uygulanmadı.

## Yeniden üretim

Filmrec proje kökünde, işlenmiş veri ve MiniLM önbelleğiyle çalışır. MODEL, Perde’nin 80463 tohumlu doğrulama paketinin model dizinidir. Bu dizin Perde-kaynak.zip içinde yer alır. İki model.pt dosyası lightgcn dalındaki deneyler/sinir_agi/sonuclar dizininde olmalı. PyTorch ve LightGBM 4.6.0 gereklidir. İki kütüphane ayrı süreçlerde çalışır. Ara dosyalar kullanıcı seçimlerini ve hedeflerini içerir, yerel kalmalıdır.

```sh
export PYTHONPATH="$PWD"
MODEL="$PWD/model"
WORK="$(mktemp -d)"
.venv/bin/python -B -m deneyler.bes_sirali.profil "$WORK"
.venv/bin/python -B -m deneyler.bes_sirali.vektor "$WORK" train dev bench fresh example
.venv/bin/python -B -m deneyler.bes_sirali.havuz "$MODEL" "$WORK" base
.venv/bin/python -B -m deneyler.bes_sirali.havuz "$MODEL" "$WORK" mix
.venv/bin/python -B -m deneyler.bes_sirali.kiyas "$MODEL" "$WORK" fit
.venv/bin/python -B -m deneyler.bes_sirali.kiyas "$MODEL" "$WORK" select
.venv/bin/python -B -m deneyler.bes_sirali.kiyas "$MODEL" "$WORK" final
.venv/bin/python -B -m deneyler.bes_sirali.tek_ag "$MODEL" "$WORK"
.venv/bin/python -B -m deneyler.bes_sirali.rapor "$WORK" "$WORK"
```
