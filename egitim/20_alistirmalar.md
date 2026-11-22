# 20 · Alıştırmalar ve cevaplar

Önce kendin cevapla, sonra buraya bak. Cevabın farklıysa ilgili bölümü tekrar oku.

---

## 01 · Büyük resim

1. **Davranış ve içerik benzerliği farkı?** Davranış: aynı kişiler iki filmi benzer biçimde puanlamış mı?
   İçerik: filmlerin konusu ve etiketleri benziyor mu?
2. **Yeni filmde neden davranış benzerliği yok?** Henüz kimse puanlamadı; ortak izleyici sayısı 0.
3. **K neyi gösterir?** Her film için saklanan en benzer film sayısı. Projede 50.
4. **split neden train'den önce?** Model yalnızca eğitim parçasından öğrenmeli; parçalar önceden ayrılmazsa test
   verisi öğrenmeye karışır (sızıntı).

## 02 · Kurulum

1. **Sanal ortam neden?** Bu projenin kütüphane sürümleri başka projelerle çakışmasın. Olmasa bir projeyi
   güncellemek ötekini bozabilirdi.
2. **`-e` ne işe yarar?** Düzenlenebilir kurulum: Kodu değiştirince yeniden kurmadan değişiklik geçerli olur.
3. **`dev` neden ayrı?** Test ve denetim araçları yalnızca geliştirirken gerekir; siteyi çalıştıran
   bilgisayarda gerekmez.
4. **`make test` ne çalıştırır?** `.venv/bin/python -m pytest -q`

## 03 · Python araçları

1. `np.argsort(-np.array([0.2, 0.9, 0.5]))` → `[1 2 0]` (0,9 en büyük, sonra 0,5, sonra 0,2).
2. İlk puana **0** verir.
3. `indptr = [0, 3, 3, 5]`: 1. satır `data[3:3]` → **0** dolu hücre.
4. Dosya doğrudan çalıştırılınca `main()` çağrılsın, başka dosyadan import edilince çağrılmasın diye.
5. Matrisin %98,8'i boş; yoğun matris 8,5 GB tutardı, seyrek matris yalnızca dolu hücreleri saklar.

## 04 · Matematik

1. a · b = 1×1 + 0×1 + 1×0 = **1**. |a| = |b| = √2. cos = 1 / 2 = **0,5**.
2. Uzunluk popülerliği taşır; bölünce yalnızca yön (zevk benzerliği) kalır.
3. w = 300 / (300 + 100) = **0,75**.
4. Hiç puan yoksa μ = (0 + 5 × g) / (0 + 5) = **g** (genel ortalama).
5. exp(−730/365) = exp(−2) ≈ **0,135**.

## 05 · Ayarlar ve indirme

1. Proje hangi bilgisayarda ya da klasörde olursa olsun kök klasör doğru bulunur.
2. İndirme yarıda kesilirse yarım dosya "tamamlanmış" sanılmasın diye.
3. `1` döndürür; `sys.exit(1)` sıfırdan farklı bir çıkış kodudur ve DVC adımı başarısız sayıp durur.
4. İçinde gizli TMDB anahtarı var; GitHub'a sızmamalı.
5. Her çağrıda `params.yaml` diskten tekrar okunurdu (yavaş, ama sonuç aynı).

## 06 · Veriyi tanımak

1. Keşif yalnızca ölçer; veriyi değiştiren adım `filter`'dır. Böylece kararları (eşikler) ölçüme dayanarak veririz.
2. Filmlerin yarısı 6 ya da daha az puan almış: uzun kuyruk.
3. Filmlerin %59'unu daha (13.176 → 5.386) ve puanların ~%5,5'ini daha kaybederdik.
4. Bellek: 25 milyon satırda int32, int64'ün yarısı kadar yer tutar.

## 07 · Filtre

1. Film silmek bazı kullanıcıları eşiğin altına düşürür, kullanıcı silmek de bazı filmleri. Denge için tekrar gerekir.
2. `item`: projenin 0'dan başlayan film numarası (matris sütunu). `movieId`: MovieLens'in orijinal numarası.
3. Zamana göre bölme her kullanıcının puanlarının eskiden yeniye sıralı olduğuna güveniyor.
4. "0,5 adımlı olmalı" kuralına: 3,3 × 2 = 6,6 tamsayı değil.
5. Yanlışlıkla eklenen ya da yanlış adlandırılmış bir sütun fark edilmeden sonraki adımlara geçebilirdi.

## 08 · Katalog ve Genome

1. `('The Godfather', 1972, None)`
2. Parantez içindeki 4 rakamı, yani yılı.
3. Genome içerik tarifidir (film nasıl bir film?), puanlar davranıştır (kim sevdi?). Genome puandan bağımsız.
4. numpy gelişmiş indeksleme tek bir C işlemiyle 15 milyon hücreyi birden yazar; Python döngüsü her biri için
   ayrı adım atar.
5. 2 film (13.172 − 13.170).

## 09 · TMDB

1. 13 bin filmin hepsi yeniden indirilirdi: saatler sürer ve API'yi gereksiz yorar.
2. Sunucu "yavaşla" diyor; hemen tekrar sormak yine reddedilir. `Retry-After` kadar bekleriz.
3. MovieLens filmlerinin numaraları (0..13171) puan tablosunda kullanılıyor; değişmemeleri gerekir.
4. Anahtarı olmayanların da pipeline'ı çalıştırabilmesi için boş ama doğru sütunlu bir dosya yazar.
5. `dict.fromkeys` sırayı korur, `set` korumaz.

## 10 · Zamana göre bölme

1. Test: floor(20 × 0,2) = **4**. Kalan 16; doğrulama: floor(1,6) = **1**. Eğitim: **15**.
2. Model gelecekteki puanları görüp geçmişi "tahmin eder"; gerçekte böyle bir bilgi yoktur.
3. Testi ayar seçiminde kullanırsak test, deneme sınavına dönüşür ve sonuç iyimser olur.
4. Her çalıştırmada farklı kullanıcılar ve saklanan filmler seçilirdi; sonuçlar tekrar üretilemez ve modeller
   aynı kullanıcılar üzerinde karşılaştırılamazdı.
5. Zaman sırası doğruysa eğitimin **en yenisi** bile doğrulamanın **en eskisinden** önce olmalı.

## 11 · Benzerlik

1. Ham puanlar hep pozitif olduğu için bütün vektörler aynı yöne yakın; "1 = sevmedim" bilgisi kaybolur.
2. Boş hücre "puanlamadı" demektir, "sevmedim" değil. Nötr (0) kalmalı.
3. n = 0 → w = 0 → s = γ · S_içerik: tamamen içerik.
4. İçerik benzerlikleri davranış benzerliklerinden yaklaşık 7 kat büyük; ölçeklenmezse içerik her şeyi ezer.
5. Negatif benzerlik zıt zevk demek; komşu sayılırsa öneriyi yanlış yöne iter.

## 12 · KNN

1. Kişiselleştirmenin gerçekten bir şey kattığını göstermek için yenilmesi gereken en basit rakip.
2. Puanlar 5 ve 2: kendi ortalaması 3,5; büzülmüş ortalama (5 + 2 + 5 × 3,5) / 7 = **3,5**. Sapmalar:
   Oyuncak Hikayesi +1,5, Cinnet −1,5. Yaratık = 0,31 × (−1,5) ≈ **−0,47** (gerçek çıktı: −0,471).
   Nemo 0,409, Yukarı Bak 1,182. Sıralama değişmez, yalnızca skorlar küçülür: kullanıcı daha az "uç" konuştu.
   (Not: Kullanıcı iki filme de 5 verseydi `ItemKNN.score` içindeki ortalama 5 olur ve bütün sapmalar 0 çıkardı.
   Sitedeki `Recommender` bu yüzden ortalamayı **bütün veri setinin** genel ortalamasına (3,54) doğru çeker.)
3. Veri 2019'da bitiyor; bugüne göre bütün puanlar yıllar önce verilmiş olurdu ve ağırlıklar sıfıra inerdi.
   Önemli olan, kullanıcının **kendi** geçmişindeki yakınlık.
4. skor(u, i) = Σ_j sapma_uj · s_ij: bütün kullanıcılar ve filmler için tek seferde.
5. Payda, az komşulu nadir filmlerde skoru şişirir; tek bir zayıf eşleşme "kesin beğenir" gibi görünür.

## 13 · Ölçmek

1. C 3. sırada: DCG = 0,5, IDCG = 1 → **NDCG = 0,5**.
2. Precision: önerilerin kaçı isabetli? Recall: beğenilenlerin kaçı önerildi?
3. İzlenmiş filmi önermek anlamsız; −∞ ilk 10'a girmesini engeller.
4. Aralık 0'ı içeriyor: Fark şans eseri olabilir, modeller berabere.
5. Bootstrap, aynı kullanıcılar üzerinde eşleşik fark hesaplamak için kullanıcı bazlı sonuç ister.

## 14 · Ayar arama ve değerlendirme

1. Test yalnızca en sonda bir kez açılır; seçim testte yapılırsa sonuç iyimser olur.
2. τ komşu grafiğini değil yalnızca skorlamayı etkiler.
3. Ayarlar seçildi; doğrulama verisi artık öğrenmeye katılabilir (daha çok bilgi).
4. Saklanan filmlerin eğitimde hiç puanı yok → davranış benzerliği 0 → komşu yok.
5. İçerik benzerliği "kimin sevdiğini" bilmez; sevilen ve sevilmeyen benzer konulu filmleri ayıramaz.
   Davranış verisi bilinen filmlerde çok daha güçlü.

## 15 · Yeni filmler

1. Tag Genome yalnızca MovieLens filmleri için hesaplandı; MovieLens 2019'da bitiyor.
2. Her metinde geçtiği için ayırt edici değil (IDF düşük).
3. Aynı kelimenin farklı alanlarda (ör. tür "Drama" ile anahtar kelime "drama") karışmaması için.
4. 1.128 etiket birbirine çok bağlı (ör. "scifi", "sci-fi"); 128 özete sıkıştırmak gürültüyü azaltır ve modeli
   küçültür.
5. Gerçek cevabını bildiğimiz filmlerde tahmini kontrol edebilmek için.

## 16 · Paket ve öneri

1. Sitenin yalnızca benzerliklere ihtiyacı var; 25 milyon puan gereksiz büyük (ve lisans gereği dağıtılamaz).
2. skor[i] = Σ_j S[i, j] · sapma[j].
3. Ortak izleyici çoksa (w ≥ 0,5) benzerlik davranıştan, azsa içerikten gelir.
4. İkisinin ölçeği çok farklı; z-skoru ikisini aynı ölçeğe getirir.
5. Popüler filmler (`rec.popular`).

## 17 · MLOps

1. `split` ve ondan sonraki adımlar (`train`, `evaluate`, `export`). Öncekiler çalışmaz.
2. MovieLens büyük ve lisanslı; testler saniyeler içinde, her bilgisayarda ve CI'da çalışabilmeli.
3. Her gönderimde kodu sıfırdan kurulmuş temiz bir bilgisayarda kurup test eder; yalnızca senin bilgisayarında
   bulunan bir dosyaya ya da ayara dayanan kod orada bozulur.
4. Her çalıştırmada farklı rastgele seçimler yapılır; sonuçlar tekrar üretilemez.
5. MovieLens lisansı yeniden dağıtıma izin vermiyor; ayrıca çok büyük.

## 18 · Sinir ağı

1. KNN: "Sevdiklerine en benzeyen film?" SASRec: "Bu diziden sonra sıradaki film?"
2. Model eğitimde cevabı (sonraki filmi) görür; ezberler ve gerçek kullanımda başarısız olur.
3. Hiçbir şey bilmeyen model her filme eşit olasılık verir: 1/13.172. Kayıp −ln(1/13.172) = ln(13.172) ≈ 9,5.
4. Aynı ölçümle ölçülmezse sayılar karşılaştırılamaz.

## 19 · Sıfırdan yap

1. `neighbor_graph()`.
2. Tek puanlı kullanıcının düz ortalaması puanın kendisi; sapma 0, bütün skorlar 0.
3. Hiç kimse puanlamadığı için hiçbir filmle benzerliği olmazdı; hiç önerilmezdi. Gerçek projede içerik
   (Genome) bu sorunu çözüyor.
4. `split`, `filter`'ın çıktısına bağlı; DVC önce `filter`'ı (ve gerekiyorsa `download`'ı) çalıştırır.

---

## Büyük final: Kendini sına

Bu soruları birine **sesli** anlatabiliyorsan projeyi anladın demektir:

1. Projemiz tek cümleyle ne yapıyor?
2. Neden film başına en az 50 puan?
3. Neden zamana göre böldük?
4. Adjusted kosinüs nedir, ham kosinüsten farkı ne?
5. "İçeriğe doğru büzülme" nedir? Formülünü yaz.
6. KNN skoru nasıl hesaplanır? Neden paydada bölme yok?
7. NDCG@10 nedir? 0,124 ne demek?
8. Bootstrap ne işe yarar?
9. Hiç puanı olmayan 2024 filmi nasıl önerilir?
10. Neden User-KNN değil de Item-KNN?
