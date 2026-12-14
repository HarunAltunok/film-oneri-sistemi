# Sunum ve canlı uygulama

14 Aralık 2026

## Akış

| Süre | Bölümler | Gösterim |
|---|---|---|
| 00:00–00:50 | 1–2 | Sırasız beş seçim ve teknoloji katmanları |
| 00:50–02:05 | 3–4 | MovieLens, zaman ayrımı ve hibrit KNN katsayısı |
| 02:05–03:25 | 5–6 | MiniLM, LightGCN ve üç katmanlı çizge yayılımı |
| 03:25–04:40 | 7–8 | SASRec dikkat ağırlıkları, 120 diziliş ve 50 + 20 aday |
| 04:40–05:55 | 9–10 | 34 özellikli LambdaRank, ağaç yolu ve son iki sıra |
| 05:55–07:10 | 11–12 | 209 profilde dört ölçüt, HSTU kararı ve güven aralığı |
| 07:10–07:40 | 13 | Tarayıcıda çıkarım ve Python ile tutarlılık |
| 07:40–09:00 | 14 | İzleyici seçimleriyle canlı gösterim |

Prova hedefi dokuz dakika anlatım ve üç dakika soru-cevap. Dört kişi sırasıyla 1–4, 5–7, 8–10 ve 11–14. bölümleri paylaşabilir. Konuşmalar ve 15 olası sorunun yanıtları [tek kaynaktan](../site/perde/konusma.js) sunuma ve 10 sayfalık prova PDF’ine gelir.

## Etkileşimli örnek

“Örneği yükle” ile Parazit, Büyük Budapeşte Oteli, Dövüş Kulübü, Ruhların Kaçışı ve Baba seçilir. Ucuz Roman birinci gelir. Yalnız o adayın dört SASRec değerini sütun medyanlarına çekmek sırasını 19’a indirir. Dengeleme Köpek Adası’nı 49. sıradan 9. sıraya taşır. Son bölümde gerçek motor yeni bir liste hesaplar.

- 3B harita aynı 2.048 filmi iki ayrı PCA izdüşümünde gösterir. Eksenler ve ölçekler iki görünüm arasında birebir karşılaştırılamaz. Beş seçimle Ucuz Roman arasındaki kosinüs değerleri özgün vektörlerden gelir.
- SASRec sahnesi kayıtlı ağın ilk katmanındaki iki dikkat başlığının ileri ve ters sıradaki çıktısını gösterir. Sayılar son konuma aittir. Model öneri üretirken 120 dizilişin tamamını hesaba katar.
- Adayların kaynakları, örnek sıralama ve beş ağacın eşikleri tarayıcıdaki modelden alınır. Ağaç seçici ilk 10 aday için çalışır. Gerçek sıralamada 220 ağacın tümü kullanılır.
- Çip katmanları, KNN bağlantıları ve LightGCN çizgesi kavramsal gösterimlerdir. [Sahne kodu](sahne.mjs), [izdüşüm ve dikkat hesabı](sahne_verisi.py), [örnek üretimi](iz.cjs).

## İnternet kapalıyken uçtan uca ölçüm

Tek dosyalık 96.059.626 baytlık HTML, aynı bilgisayarda Chrome ve Playwright, her görünüm için bir koşu. Yalnız ilk satırdaki koşuda hareketler açık. Bunlar masaüstü tarayıcısında farklı ekran boyutlarıdır. Fiziksel telefon kıyaslaması yapılmadı.

| Ekran | Sayfa ve fontlar | 13. bölüm geçişi ve model hazırlığı | Düğmeden ilk görünür afişe | Listeyi hesaplayıp çizme |
|---|---:|---:|---:|---:|
| 1366 × 768 | 983 ms | 1283 ms | 190 ms | 111 ms |
| 390 × 844 | 292 ms | 326 ms | 179 ms | 96 ms |
| 320 × 710 | 317 ms | 325 ms | 179 ms | 96 ms |
| 768 × 1024 | 300 ms | 324 ms | 177 ms | 94 ms |
| 1280 × 720 | 302 ms | 326 ms | 174 ms | 96 ms |
| 1920 × 1080 | 291 ms | 334 ms | 174 ms | 95 ms |
| 1440 × 900 | 298 ms | 318 ms | 178 ms | 96 ms |

Son sütun düğmenin JavaScript ile tetiklenmesinden sonraki iki animasyon karesine kadar geçen süreyi içerir. Afiş görünürlüğü geçiş animasyonunun tamamlandığı anı ölçmez. Ağ gecikmesi kapsam dışıdır. İlk satırda 13. bölümün giriş animasyonu da geçiş süresine dahildir. Küçük ekranlarda içerik dikey kayar.

[Entegrasyon testi](sunum-check.cjs) gezinmeyi, notları, grafikleri, kayıtlı örneği, canlı sıralamayı, açıklamayı, oy verip geri almayı ve sunuma dönüşü denetler. İlk boyutta yeni oturum da sınanır. Python ile tarayıcı karşılaştırması ayrıca 209 aynı sıralı liste verdi. Bu, 209 isabet anlamına gelmez. Gelecek yüksek puanlarından birini ilk onda bulan liste sayısı 56’dır.

## Katılımcı denemesi

Katılımcı beş favorisini kendisi seçer. İlk on film kendisine aynı sırada gösterilir. İzlemek istediği en az bir film olup olmadığı sorulur. Aynı katılımcının birden çok listesini farklı insanlar olarak saymayın. Gerçek izleme, gönüllü istek beyanı ve arayüzün kullanılabilirliği farklı ölçülerdir. Katılımcı seçimleri ve yanıtları depoda tutulmaz.

Önceki tarihsel sonuçlar [deney kararı](../deneyler/bes_sirali/KARAR.md) ve [ilk tarayıcı kaydı](PILOT.md) içindedir. Sunumda kullanılan NDCG@10 değeri toplu kalite ölçümünden gelir.
