# Perde · 50 KNN + 20 SASRec

[Güncel sırasız değerlendirme](SIRASIZ.md) 255 kişinin saklı beğenilerini ölçüyor. Aşağıdaki zaman sıralı sonuçlar önceki deneyin kaydıdır.

14 Aralık 2026 · Yerel Python motoru · `only_sasrec`

## Sunumda anlatılacak akış

Kullanıcı sevdiği beş filmi seçer. Hibrit KNN, içerik ve izleyici puanlarına göre en fazla 50 benzer film bulur. SASRec, kullanıcıların geçmiş puanlama dizilerinden öğrendiği ilişkilerle listeye 20 farklı film ekler. LambdaRank adayları sıralar. İlk sekiz öneriyi koruruz. Son iki sırada, henüz listede karşılığı olmayan seçimlere öncelik veririz.

**5 seçim → 50 + 20 aday → LambdaRank → 8 + 2 öneri**

## Teknik karar

SASRec beş filmin 120 dizilişindeki ham skorları ortalar. Böylece tıklama sırası önerileri değiştirmez. LambdaRank, LightGCN, Tag Genome ve MiniLM dahil 30 temel özelliği SASRec’in dört özelliğiyle birlikte kullanır. Toplam 34 özellik ve 220 ağaç vardır. HSTU karşılaştırma deneyinde saklanır. Varsayılan yol HSTU kodunu, ağırlıklarını ve karma sıralayıcıyı yüklemez.

## Kararın dayanağı

Ana değerlendirmede 9.523 profilde karma sürüm %46,84, SASRec’in tek başına 20 ek aday getirdiği sürüm %46,78 ve önceki Perde %40,63 isabet buldu. Önceki 9.527 kişilik grupta oranlar sırasıyla %47,49, %47,21 ve %41,62. Bu iki grubun erken puanları sinir ağlarının eğitimine girdi. İkinci grupta SASRec’li sürüm NDCG@10 ölçütünde az farkla önde.

Kullanıcı bazında son kontrol, eğitim matrisinin dışında kalan 209 profili kapsıyor. Eğitilmiş ağırlıkların dosya özetleri önceki deneyle eşleşti. Bu testte model veya parametre seçimi için yeniden eğitim yapılmadı.

| Yöntem | İsabetli liste | Hit@10 | NDCG@10 | Beş seçimin katkısı | Ortanca süre | P95 |
|---|---:|---:|---:|---:|---:|---:|
| Önceki Perde | 38 | %18,18 | 0,05579 | %45,45 | 0,52 ms | 0,77 ms |
| **50 KNN + 20 SASRec** | **56** | **%26,79** | **0,09422** | **%55,50** | **2,61 ms** | **2,96 ms** |
| **50 KNN + 10 SASRec + 10 HSTU** | **58** | **%27,75** | **0,09667** | %53,59 | 4,31 ms | 4,77 ms |

Karma sürüm önceki Perde’ye göre 27 profilde ilk 10’a isabet ekledi, 7 profilde isabet kaybetti. Net fark +20 liste, +9,57 yüzde puan. Eşleşik 1.000 bootstrap tekrarında %95 aralığı +4,31 ile +15,31 yüzde puan arasında.

SASRec’in 20 ek aday getirdiği sürüme göre karma sürüm 9 isabet kazandı, 7 isabet kaybetti. Hit@10 farkı +0,96 yüzde puan, %95 aralığı −2,39 ile +4,78. NDCG@10 farkı +0,00244, aralığı −0,01118 ile +0,01708. İki sürümün eşdeğerliği kanıtlanmış değil. SASRec’li sürüm daha hızlı ve beş seçime birden pozitif KNN bağlantısı sağlayan liste oranında biraz önde. HSTU’nun ek katkısı belirsiz kaldığı için tek sıralı ağla çalışan, sunumda anlatması daha kolay olan 50 + 20 yolunu seçtik. 9.523 profilde bu seçim 4.461 yerine 4.455 isabetli liste verdi. Eğitim dışındaki 209 profilde fark 2 listeydi.

## Sınırlar

- Ham MovieLens verisinde 299 kullanıcı eğitim matrisinin dışında kaldı. 298’inin katalogla eşleşen puanı, 248’inin yeterli geçmiş beğenisi vardı. Kişi başına son %20’yi ayırınca geçmişte en az beş yüksek puanı ve geçmiş bitişinden kesinlikle sonra en az bir 4+ hedefi olan 209 kişi kaldı. Bu kişiler 20 puan filtresinin altında kaldığından küçük, seçilmiş bir örneklem. Yüzdeler genel kullanıcı kitlesine doğrudan taşınamaz.
- İlk 10’da en az bir hedef varsa liste isabetli sayıldı. Kullanıcıların puanları eğitim matrisine girmedi. Ortak film kataloğu ve etiketler aynı veri kaynağından geliyor. Haricî bir veri kümesi veya canlı deney kullanılmadı.
- Süreler yerel Python işleminde modeller belleğe alındıktan sonra 209 ayrı istekte ölçüldü. Kullanıcı arayüzü, ağ ve ilk yükleme hariç. Tablo toplu kalite ölçümünü gösteriyor. Tek tek çağrılarda karma modelin 194 listesi aynı sırayı, 208 listesi aynı film kümesini korudu. SASRec sürümünde bu sayılar 201 ve 206. İsabet sayıları aynı kaldı. Tekil NDCG@10 değerleri sırasıyla 0,09674 ve 0,09403.
- Yerel motor MovieLens bölümündeki 13.172 film için çalışır. Bu ölçümden sonra [Perde.html için tarayıcı doğrulaması](../../perde/PILOT.md) tamamlandı. Sonraki [etkileşimli sunum](../../perde/SUNUM.md) bu motoru tarayıcıda çalıştırıyor. FastAPI öneri uçları eski sürümü kullanıyor.

## Paket ve doğrulama

`Perde-50-20.zip` yerel filmrec projesi için model dosyaları ve çıkarım kodu içerir. Projenin işlenmiş verileri, MiniLM önbelleği ve kurulu bağımlılıkları gerekir. Ayrı dizine çıkarılan paket, HSTU kodu ve ağırlıkları olmadan 209 profilde 56 isabeti tekrarladı. Her profilde ilk beş seçim dışarıda kaldı ve on farklı film döndü.

Paket kökünden örnek kullanım aşağıdadır. Sayılar filmrec kataloğundaki iç film kimlikleridir.

```python
from pathlib import Path
from deneyler.bes_sirali.motor import local_engine

with local_engine(Path("model"), Path("siralamalar")) as oner:
    print(oner([8523, 9077, 9790, 9951, 11239]))
```

Tam proje ortamında eski modelleri de karşılaştırmak için `comparisons=True` kullanılabilir. Bu seçenek eski karma ve referans model dosyalarını gerektirir.
