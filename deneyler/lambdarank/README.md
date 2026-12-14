# Beş seçimden on öneriye · LambdaRank deneyi

14 Aralık 2026 · 9.483 uygun final profili · 13.172 MovieLens filmi

**Sonuç.** Aynı 50 adaydan ilk 10'u seçerken, önceden seçilmiş LambdaRank modeli 3.935, dengeli KNN 3.589 isabetli liste üretti. Net kazanç 346 liste. Sıralama kalitesi arttı, ancak beş seçimin de katkı verdiği listelerin oranı düştü. İlk deneyde Perde’de değişiklik yapmadık. Sonraki [bağımsız 8+2 doğrulaması ve Perde entegrasyonu](../../perde/DOGRULAMA.md) ayrı bir kullanıcı grubunda tamamlandı.

## Final sonuçları

Bir kişinin geçmişte seçtiği beş filmi gizledik. Bu kişinin daha sonra en az 4 puan verdiği filmlerden biri ilk 10'a girdiyse listeyi isabetli saydık. Hit@10 bu listelerin oranı. Birincil ölçüt NDCG@10, hedeflerin daha üst sıralara gelmesini ödüllendirir. Recall@10, hedef kümesinin ilk 10'da bulunan payının kullanıcı ortalamasıdır.

| Yöntem | İsabetli liste | Hit@10 | NDCG@10 | Recall@10 | Beş seçim de katkı verdi |
|---|---:|---:|---:|---:|---:|
| Aynı 50 filmi popülerliğe göre sırala | 2.614 | %27,57 | 0,04919 | %4,79 | %11,21 |
| Ham KNN | 3.476 | %36,66 | 0,07438 | %6,79 | %24,92 |
| Dengeli KNN, önceki referans | 3.589 | %37,85 | 0,07531 | %6,94 | %56,76 |
| 40 KNN + 10 ek aday, sabit karma puan | 3.555 | %37,49 | 0,07500 | %6,85 | %41,42 |
| LambdaRank, 50 KNN adayı, LightGCN özelliği yok | 3.952 | %41,67 | 0,08998 | %8,28 | %31,46 |
| **Önceden seçilen LambdaRank, 50 KNN adayı ve LightGCN özellikleri** | **3.935** | **%41,50** | **0,08972** | **%8,27** | **%31,75** |
| LambdaRank, 40 KNN + 10 ek aday | 3.955 | %41,71 | 0,08894 | %8,15 | %30,22 |

Son sütunda her seçimin en az bir öneriye KNN üzerinden pozitif katkı yapması aranır. Bu ölçüt farklı zevklerin tam temsilini veya kullanıcı memnuniyetini doğrudan ölçmez. KNN bağlantısı olmayan karma adaylar bu ölçütte katkı veremez.

### Kazanım nereden geliyor?

- KNN'nin 50 adayı içinde en az bir hedef 6.581 kişide vardı. Seçilen LambdaRank modeli ile referansın adayları aynı. 1.052 profil ilk 10'da isabet kazanırken 706 profil kaybetti. Net Hit@10 farkı +3,65 yüzde puan. Eşleşik %95 aralığı [+2,84, +4,57] yüzde puan.
- Birincil NDCG@10 farkı +0,01441, %95 aralığı [+0,01225, +0,01641]. Göreli artış %19,13. İlk sıranın isabeti %7,36'dan %9,41'e çıktı. KNN'nin ilk filmini koruduğumuz ek kontrolde de 3.933 isabetli liste elde edildi.
- LightGCN özellikli sürüm ile bu özellikleri kullanmayan LambdaRank arasındaki NDCG@10 farkı −0,00026, %95 aralığı [−0,00154, +0,00107]. LightGCN'in ek faydası belirsiz. Üç LambdaRank sürümünü final skoruna göre yeniden seçmedik.
- Toplam farklı öneri sayısı 4.340'tan 3.841'e indi. Beş seçim ölçütü 25,01 yüzde puan düştü. Örneğin Ratatuy, VOL-İ, Zindan Adası, Başlangıç ve Yıldızlararası seçiminde Yukarı Bak üçüncü sıradan ilk sıraya çıktı. Geliş listeye girdi, Oyuncak Hikayesi 3 çıktı. Bu sabit örnek açıklama amaçlıdır.
- Kazanç, bu çevrimdışı örneklemdeki gelecekteki yüksek puanları tahmin etmeyle ilgili. Geçmiş puanlar gerçek bir oturumda kullanıcının seçeceği beş filme tam olarak karşılık gelmeyebilir.

## Final sonrasında, yalnız geliştirme grubunda yapılan kontrol

İlk sekiz veya dokuz öneriyi sabit tuttuk. Kalan her konuma, henüz KNN üzerinden temsil edilmeyen en çok seçime katkısı olan filmi aldık. Eşitlikte LambdaRank sırasını koruduk.

| 9.519 geliştirme profili | Hit@10 | NDCG@10 | Beş seçim de katkı verdi |
|---|---:|---:|---:|
| Dengeli KNN | %37,91 | 0,07566 | %56,66 |
| LambdaRank | %42,47 | 0,09109 | %31,37 |
| Son bir sırayı dengele | %42,60 | 0,09102 | %53,83 |
| Son iki sırayı dengele | %42,57 | 0,09089 | %61,11 |

**Bir sonraki deney için öneri.** İlk sekizi koruyan kuralı yeni bir grupta sına. Bu kontrol final sonuçları görüldükten sonra tasarlandı. Yalnızca geliştirme grubunda ölçüldü. Bağımsız doğrulama yapılana kadar sonuç keşif amaçlıdır.

## Yöntem ve sınırlar

1. Eski altı kullanıcı grubunu yeniden oluşturduk. İlk üçünü sıralayıcı eğitimi, dördüncüyü geliştirme için kullandık. Önceki altı gruba girmeyen 10.000 kişiyi 70463 tohumu ile final için ayırdık. Geriye kalan 112.242 kişilik grubun fit ve val dönemlerindeki 13.662.685 puanıyla KNN'yi kurduk. Sıralama, geliştirme ve final grupları bu grafa girmedi.
2. Önceki LightGCN paketinin eğitiminde yeni final kullanıcıları bulunabildiği için aynı mimariyi bu ayrımla CPU'da üç tur yeniden eğittik. 6.948.726 pozitif bağlantı kullandık. Üç tur kararı önceki deneyden geldi. Önceki raporun sayılarıyla bu deneyin sonuçları farklı örneklemlerden geliyor.
3. Her profilin fit ve val geçmişinde 4 veya üstü puan alan son beş filmi eşit ağırlıkla kullandık. Testte geçmişin son zamanından kesinlikle sonra 4 veya üstü puan alan filmler hedef oldu. En az bir hedef arandı. Kronoloji kişi bazında. Filmler için ortak bir tarih kesimi yok. Puanlanmayan adaylar da sıfır etiket alıyor, bu adayların gerçekten sevilmediği bilinmiyor.
4. 30.000 eğitim kullanıcısından 28.559 profil uygun kaldı. Seçilen modelin havuzunda pozitif ve sıfır etiketi birlikte bulunan 19.786 profil, 989.300 aday satırı ve 51.152 pozitif etiket vardı. Aday havuzunda hedefi olmayan uygun profiller de geliştirme ve final ölçümüne katıldı. İdeal NDCG paydası kişinin tüm hedefleriyle hesaplandı.
5. [LightGBM LambdaRank](https://lightgbm.readthedocs.io/en/v4.6.0/Parameters.html#lambdarank_truncation_level) kullanıcı başına bir sıralama grubu kullandı. Özellikler KNN katkıları, yalnız graf eğitiminden hesaplanan puan istatistikleri, yıl, tür, dil, yönetmen, Tag Genome, yerel MiniLM özetleri ve isteğe bağlı dört LightGCN benzerliğidir. Kullanıcı ve film kimlikleri model girdisi olmadı. Güncel katalog ve topluluk etiketleri geçmişin tam anlık görüntüsü olmayabilir.
6. İlk taramada 220 ağaç sınırına ulaşıldı. Final verileri açılmadan geliştirme araması 20, 40, 80, 140, 220, 320, 460, 650 ve 900 ağaca genişletildi. 9.519 geliştirme profilinde NDCG@10 ile sırasıyla 460 ağaçlı LightGCN'siz model, 220 ağaçlı LightGCN özellikli model ve 320 ağaçlı karma havuz modeli kendi gruplarında seçildi. Bunların geliştirme NDCG@10 değerleri 0,08971, 0,09109 ve 0,08998. Ortadaki model final öncesinde sabitlendi.
7. Birincil karşılaştırma seçilen model ile dengeli KNN arasındaki NDCG@10 farkıdır. 1.000 tekrarlı eşleşik kullanıcı bootstrap aralıkları her karşılaştırma için ayrı hesaplandı. İkincil ölçütlere çoklu karşılaştırma düzeltmesi uygulanmadı.

## Tekrar üretim

Yerel filmrec projesi, işlenmiş verileri ve daha önce oluşturulmuş MiniLM önbelleği gereklidir. Deney kodu deneyler/lambdarank klasöründe bulunur. Arşivdeki model klasörü, mevcut veriyle örnek çalıştırmak için hazırdır. Proje kökünden komutları aşağıdaki gibi çalıştırabilirsin. Bu örnek arşivin içeriğinin proje kökünde olduğunu varsayar.

```sh
uv pip install --python .venv/bin/python --target data/cache/lr_deps --no-deps lightgbm==4.6.0
export PYTHONPATH="$PWD:$PWD/data/cache/lr_deps"
.venv/bin/python -B -m deneyler.lambdarank.ornek model
.venv/bin/python -B -m pytest -q -p no:cacheprovider tests deneyler
```

Yeni eğitimi ayrı bir çalışma klasöründe başlat. PyTorch ve LightGBM komutları bağımsız süreçlerde çalışır. Ara dosyaları ve profil etiketlerini Git'e ekleme.

```sh
W=data/cache/lambdarank_yeni
.venv/bin/python -B -m deneyler.lambdarank.graf "$W"
.venv/bin/python -B -m deneyler.lambdarank.graf "$W" --light
.venv/bin/python -B -m deneyler.lambdarank.aday "$W"
.venv/bin/python -B -m deneyler.lambdarank.sirala "$W"
.venv/bin/python -B -m deneyler.lambdarank.sirala "$W" --final
.venv/bin/python -B -m deneyler.lambdarank.denge "$W"
```
