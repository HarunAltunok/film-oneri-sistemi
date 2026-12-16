# Perde sinema sürümü

Tek HTML dosyası 40 sahneyi, Perde uygulamasını, 12 sessiz videoyu ve fotoğrafları içerir. Sunum tek başına açılır. Sahne numaraları, kumanda kullanımı ve metin için v3 prova kartları geçerlidir. İçerik 43 ilerleme ile tamamlanır.

## Kurgu

- 06. sahnede üç derinlikte yeşil harfler ve sayılar tarayıcıda çizilir. Fotoğraflar film kareleridir.
- 15, 16, 31 ve 36. sahnelerde videonun parlak pikselleri örneklenir. Geçiş sırasında parçacıklar temsilin bulunduğu bölgeye akar. Sonraki görselleştirme Perde'nin kendi verisinden gelir. Geçiş tanecikleri veriyi ölçmez.
- 20, 29, 30 ve 39. sahnelerde kesitler çapraz geçişle döngüye girer.
- 01, 03, 38 ve 40. sahnelerde kesit bitince alttaki film karesi görünür.
- Kullanıcı M ile hareketi kapatınca film oynatıcı kaldırılır. Donanım videoyu oynatamazsa metin ve asıl diyagram okunabilir durumda kalır.

## Yerel paketleme

V3 README dosyasındaki D, V, W ve NODE_PATH değişkenleri kullanılır. Yerel çalışma klasöründe backs/stills.json, listelenen JPEG dosyaları, reels/reels.json ve 12 kısa MP4 yer alır. Bunlar yeniden paketleme için yeterlidir. Tam uzunlukta kaynak filmleri gerektiren reels.py sadece yeniden kurgu için yazıldı.

```sh
export R="$D/work/perde-cinema"
.venv/bin/python -B perde/sahne_v4/pack.py
node perde/sahne_v4/test.cjs
```

Perde-Goruntu-Plani-v4.md içinde film karelerinin bağlantıları, video kaynakları, süreleri ve sahnelerdeki işlevleri var. Tam filmler ve sesler pakete dahil edilmedi. Proje içindeki test.cjs, Chrome'da çevrimdışı oynatma ve geçişleri denetler. preview.cjs kısa bir ekran kaydı için kareleri ve FFmpeg concat listesini oluşturur.
