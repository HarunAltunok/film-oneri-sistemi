# Sunum ve canlı uygulama

14 Aralık 2026

## Akış

| Süre | Bölümler | Gösterim |
|---|---|---|
| 00:00–01:10 | 1–2 | Beş favoriden yola çıkan araştırma sorusu ve örnek seçimler |
| 01:10–03:00 | 3–4 | Zaman ayrımı ve ortak izleyici sayısına göre değişen KNN katsayısı |
| 03:00–04:55 | 5–6 | 50 + 20 aday, SASRec ve 34 özellikli LambdaRank |
| 04:55–06:45 | 7–8 | Son iki sırayı dengeleme ve dört ölçütle karşılaştırma |
| 06:45–07:35 | 9 | HSTU kararı, güven aralığı ve yeni filmler |
| 07:35–09:00 | 10 | İzleyicinin seçimleriyle gerçek motoru çalıştırma |

Sonrasında üç dakika soru-cevap için 15 cevaplık bir havuz var. Dört kişi için olası bölüm paylaşımı 1–3, 4–5, 6–7 ve 8–10. Süreler prova hedefidir. Konuşma metni ve yanıtlar [tek kaynaktan](../site/perde/konusma.js) sunuma ve prova PDF’ine gelir.

**Örnek akış** — Örneği yükle ile Parazit, Büyük Budapeşte Oteli, Dövüş Kulübü, Ruhların Kaçışı ve Baba seçilir. Ucuz Roman birinci gelir. Yalnız o adayın dört SASRec değerini sütun medyanlarına çekmek sırasını 19’a indirir. Köpek Adası 49. sıradan 9. sıraya gelir. Anahtarlar bu sabit örneğin iki durumunu gösterir. Canlı gösterim listeyi yeniden hesaplar.

## İnternet kapalıyken uçtan uca ölçüm

Tek dosyalık 96.531.572 baytlık yerel HTML, aynı bilgisayarda Chrome ve Playwright, her görünüm için bir koşu. Yalnızca ilk satırdaki koşuda hareketler açık. Bunlar masaüstü tarayıcısında farklı ekran boyutlarıdır. Fiziksel telefon kıyaslaması yapılmadı.

| Ekran | Sayfa ve fontlar | 9. bölüme geçiş ve model hazırlığı | Düğmeden ilk görünür afişe | Listeyi hesaplayıp çizme |
|---|---:|---:|---:|---:|
| 1366 × 768 | 231 ms | 481 ms | 183 ms | 107 ms |
| 390 × 844 | 223 ms | 332 ms | 180 ms | 94 ms |
| 320 × 710 | 224 ms | 337 ms | 176 ms | 93 ms |
| 768 × 1024 | 225 ms | 338 ms | 183 ms | 108 ms |
| 1280 × 720 | 229 ms | 338 ms | 176 ms | 108 ms |
| 1920 × 1080 | 229 ms | 336 ms | 178 ms | 108 ms |
| 1440 × 900 | 228 ms | 337 ms | 182 ms | 108 ms |

Son sütun düğmenin JavaScript ile tetiklenmesinden sonraki iki animasyon karesine kadar geçen süreyi içerir. Afiş görünürlüğü geçiş animasyonunun tamamlandığı anı ölçmez. Ağ gecikmesi kapsam dışıdır. Kaynak sayfası ve ayrı Perde.html ile de yedi boyutta geçişi doğruladık. Küçük ekranlarda içerik dikey kayar.

[Entegrasyon testi](sunum-check.cjs) gezinmeyi, notları, grafikleri, kayıtlı örneği, canlı sıralamayı, açıklamayı, oy verip geri almayı ve sunuma dönüşü denetler. İlk boyutta yeni oturum da sınanır. Python ile tarayıcı karşılaştırması ayrıca 209 aynı sıralı liste verdi. Bu, 209 isabet anlamına gelmez. Gelecek yüksek puanlarından birini ilk onda bulan liste sayısı 56’dır.

## Katılımcı denemesi

Katılımcı beş favorisini kendisi seçer. İlk on film kendisine aynı sırada gösterilir. İzlemek istediği en az bir film olup olmadığı sorulur. Aynı katılımcının birden çok listesini farklı insanlar olarak saymayın. Gerçek izleme, gönüllü istek beyanı ve arayüzün kullanılabilirliği farklı ölçülerdir. Katılımcı seçimleri ve yanıtları depoda tutulmaz.

Önceki tarihsel sonuçlar [deney kararı](../deneyler/bes_sirali/KARAR.md) ve [ilk tarayıcı kaydı](PILOT.md) içindedir. Sunumda kullanılan NDCG@10 değeri toplu kalite ölçümünden gelir.
