# Film özetleri ilk 10 öneriyi iyileştiriyor mu?

**Karar** — Beş seçimi tek tek dengeleyen yöntemi sonraki deneylerde karşılaştırma noktası olarak tutuyoruz.
İngilizce özetlerden alınan ek bilginin sıralamayı iyileştirdiğine dair yeterli kanıt çıkmadı.
Ana uygulama ve dağıtılan model paketi değişmedi.

## İlk 20 aday sabitken

9.519 kişilik yeni doğrulama grubunda bir listeyi isabetli saymak için kişinin daha sonra en az
4 puan verdiği filmlerden birinin ilk 10 öneride bulunması gerekiyor. NDCG@10 bu filmlerin
üst sıralarda görünmesini ödüllendiriyor. Recall@10 ise kişinin hedef filmlerinin ne kadarının
bulunduğunu ölçüyor.

| Yöntem | İsabetli liste | Hit@10 | NDCG@10 | Recall@10 |
|---|---:|---:|---:|---:|
| Hibrit KNN | 3.476 | %36,52 | 0,074231 | %6,69 |
| Beş seçimi tek tek dengele | 3.563 | %37,43 | 0,075522 | %6,93 |
| Dengeleme + MiniLM | 3.576 | %37,57 | 0,075481 | %6,94 |
| Dengeleme + TF-IDF | 3.576 | %37,57 | 0,075534 | %6,93 |

**Dengelemenin katkısı.** Hibrit KNN'ye göre 335 yeni isabet ve 248 kayıp var. Net 87 ek isabet,
yani +0,91 yüzde puan. %95 güven aralığı [+0,43, +1,44] yüzde puan. NDCG@10 farkı
+0,001291 ve aralığı [+0,000520, +0,002037].

**Özetlerin ek katkısı.** MiniLM tekil dengelemeye göre 35 yeni isabet sağladı ve 22 isabet kaybetti.
NDCG@10 farkı −0,000041 ve %95 aralığı [−0,000250, +0,000161]. TF-IDF için aynı fark
+0,000012 ve aralığı [−0,000196, +0,000245]. İki metin yöntemi de toplam 3.576 kişide isabet sağladı.
Bunların 21'i yalnız MiniLM, 21'i yalnız TF-IDF ile isabet aldı.

Örneğin Ratatouille, WALL·E, Shutter Island, Inception ve Interstellar seçildiğinde iki metin
yöntemi de The Martian'ı 10'dan 9'a alıyor. How to Train Your Dragon bir sıra geriliyor.
İlk 10'a giren filmler aynı. Tam listeler [ölçüm çıktısında](sonuclar.json) yer alıyor.

## Hedefler hangi aşamada kayboldu?

Tekil dengelemenin isabet bulamadığı 5.956 profilin 4.703'ünde (%79) ilk 20 aday arasında
hiç hedef yoktu. Diğer 1.253 profilde ise en az bir hedef ilk 20'ye girdi ve ilk 10'un dışında kaldı.
Dolayısıyla aynı 20 filmi sıralayan bir yöntem, bütün doğru cevapları önceden bilse bile
en fazla 4.816 profilde (%50,59) isabet sağlayabilir.

### Beş ek aday nereden gelmeli?

İlk sonuçları gördükten sonra aynı grup üzerinde iki ek kontrol yaptık. Bunlar keşif amaçlı.
İlk kontrolde ilk 20 filmi koruduk. Herkese tam beş farklı film daha ekledik. KNN için
21–25. sıraları kullandık. Metin yöntemlerinde beş seçimden herhangi birine en yakın beş yeni
filmi aldık. Yeterli pozitif benzerlik yoksa listeyi KNN sırasıyla tamamladık.

| Aday kaynağı | En az bir hedef içeren havuz | İlk 20'ye göre ek profil |
|---|---:|---:|
| İlk 20 KNN | 4.816 | — |
| İlk 20 + 5 KNN | 5.301 | +485 |
| İlk 20 + 5 MiniLM | 4.891 | +75 |
| İlk 20 + 5 TF-IDF | 4.883 | +67 |

MiniLM, KNN'nin 25 adayla kaçırdığı 60 profile hedef getirdi. Buna karşılık KNN'nin bulduğu
470 profilin hedefini kaçırdı. Bu ölçüm, ilk 10 öneriyi göstermeden önceki aşamayı anlatıyor.

### Daha büyük KNN havuzu ilk 10'u nasıl etkiledi?

İkinci kontrolde yalnızca sıralama öncesindeki KNN aday sınırını değiştirdik. Her seferinde
aynı tekil dengeleme ile 10 öneri seçtik.

| Aday sınırı | İsabetli liste | Hit@10 | NDCG@10 | Beş seçim de katkı verdi |
|---|---:|---:|---:|---:|
| 20 | 3.563 | %37,43 | 0,075522 | %38,83 |
| 25 | 3.593 | %37,75 | 0,075628 | %43,43 |
| 50 | 3.610 | %37,92 | 0,075687 | %56,62 |

50 adayla 174 profil isabet kazandı, 127 profil kaybetti. Net fark +47. NDCG@10 farkının
%95 aralığı [−0,000327, +0,000629] olduğundan sıralama kalitesinde artış belirsiz.
Son sütun, beş seçimin her birinin en az bir önerinin puanına pozitif katkı verdiği profil oranı.
Tek bir öneri birden fazla seçimden katkı alabilir. Bu, beş ayrı zevkin temsil edildiğini göstermez.
50 adaylı yöntemi yeni bir grupta sınamak için gerekçe var.

## Deney düzeni

- [Önceki deneydeki](../coklu_ilgi/README.md) geliştirme grubunu koruduk. Doğrulama için daha
  önce değerlendirilen üç grubun dışından 2026 tohumu ile 10.000 kişi ayırdık. Geliştirme ve bu
  doğrulama grubunun puanlarını eğitimden çıkardık. 142.242 kişinin 17.334.573 geçmiş puanıyla
  tek ortak hibrit KNN grafı kurduk. Test puanları eğitime girmedi.
- Geçmişte en son 4 veya üstü puan verilen beş film eşit ağırlıklı seçimleri temsil ediyor.
  Son geçmiş puanından kesinlikle sonra 4 veya üstü puan verilen test filmleri hedef oldu.
  Beş seçimi ve en az bir hedefi olan 9.530 geliştirme, 9.519 doğrulama profili kaldı.
- Film kimliğine göre hizalanmış 13.172 MovieLens filminin 13.039'unda İngilizce özet var.
  [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) için
  en çok 256 token kullandık. Dolguyu dışarıda bırakarak son katmanın ortalamasını aldık.
  384 boyutlu vektörleri birim uzunluğa getirdik, geçerli filmlerin ortalama vektörünü çıkardık
  ve yeniden normalleştirdik. TF-IDF için aynı özetleri, İngilizce durak kelime filtresiyle kullandık.
  Özeti eksik filmler iki yöntemde de sıfır vektör aldı.
- Her adayın beş seçimle kosinüs benzerliklerinin en büyüğünü sıfırdan aşağı düşmeyecek şekilde
  aldık. Hibrit puanını `1 + β × benzerlik` ile çarptık. İlk sırayı koruyup sonraki dokuz
  sırada önceki deneyin tekil dengelemesini α = 0,65 ile kullandık. Seçimlerin katkı payları
  özgün hibrit puandan geldi. β = 0 tekil dengelemeye karşılık geliyor.
- Her metin yöntemi için 0,1 / 0,3 / 1 / 3 arasından geliştirme NDCG@10 değerine göre pozitif
  katsayı seçtik. MiniLM için 0,1, TF-IDF için 0,3 çıktı. Bunları doğrulama öncesi sabitledik.
  Güven aralıkları kullanıcılar üzerinden 1.000 tekrarlı eşleşik bootstrap ile ayrı ayrı hesaplandı.
  Çoklu karşılaştırma düzeltmesi uygulanmadı.
- Ana senaryoda sistem sadece seçilen beş filmi gizliyor. Puanlanan tüm geçmişi gizleme
  kontrolünde tekil dengeleme 4.356, MiniLM 4.353, TF-IDF 4.352, hibrit KNN 4.225 isabet verdi.
- Kullanıcılar arası ortak bir tarih sınırı yok. Katalog, etiketler ve özetler güncel yerel
  anlık görüntüden geliyor. Bu ölçüm geçmiş puanlarla yapılan bir simülasyon. Gerçek kullanıcı
  memnuniyeti ve puansız yeni TMDB filmlerinin keşfi için ayrı değerlendirme gerekiyor.

## Tekrar üretim

Yerel veri, proje ortamı ve bu çalışmada hazırlanan `data/cache/anlamsal` önbelleğiyle proje kökünden
çalışır. İlk iki komut sırasıyla [ana sonuçları](sonuclar.json) ve [ek kontrolleri](adaylar.json)
günceller. JSON dosyaları yalnız toplu sonuçlar ve sabit örnek içerir.

```sh
.venv/bin/python -B -m deneyler.anlamsal.anlamsal
.venv/bin/python -B -m deneyler.anlamsal.adaylar
.venv/bin/python -B -m pytest -q -p no:cacheprovider tests deneyler
```

Önbellek Git'e girmez. Başka bir makinede veya özetler değiştiğinde önce aşağıdaki adımla üretilebilir.
Model dosyalarının SHA-256 değerleri kodda doğrulanır. İndirme sonrasında tüm hesap yerel CPU'da yapılır.

```sh
cache=data/cache/anlamsal
mkdir -p "$cache"
url=https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41
curl -fsSL "$url/tokenizer.json" -o "$cache/tokenizer.json"
curl -fsSL "$url/onnx/model.onnx" -o "$cache/model.onnx"
deps=$(mktemp -d)
uv pip install --target "$deps" --python .venv/bin/python --no-deps \
  onnxruntime==1.32.0 tokenizers==0.23.3 flatbuffers==26.12.11
PYTHONPATH="$deps" .venv/bin/python -B -m deneyler.anlamsal.vektor
```
