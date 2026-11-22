# 00 · Sözlük

Takıldığın her kelime burada. Alfabetik sırayla. Her terimin yanında, en çok geçtiği bölüm yazılı.

| Terim | Basit anlamı | Bölüm |
|---|---|---|
| **Adjusted kosinüs** | Kosinüs benzerliği, ama önce her kişinin kendi ortalama puanı çıkarılır. "Herkese 5 veren" ile "herkese 2 veren" kişiyi eşitler. | 11 |
| **API** | Bir programın başka bir programdan veri istemesi için kapı. TMDB'den film bilgisi API ile alınır. | 09 |
| **argsort** | Bir listeyi sıralasaydın, elemanların hangi sırayla dizileceğini (konumlarını) veren numpy fonksiyonu. | 03 |
| **Bootstrap** | Elimizdeki kullanıcılardan tekrar tekrar rastgele örnek çekip sonucun ne kadar sağlam olduğunu ölçme yöntemi. | 13 |
| **Büzülme (shrinkage)** | Az kanıta dayanan bir sayıyı daha güvenli bir değere doğru çekmek. Az ortak izleyicili benzerlik küçültülür. | 11 |
| **CI (sürekli entegrasyon)** | Her kod gönderiminde testleri otomatik çalıştıran sistem (GitHub Actions). | 17 |
| **Cold start (soğuk başlangıç)** | Hakkında hiç bilgi olmayan yeni bir film ya da kullanıcı. | 15 |
| **CSR matris** | Seyrek matrisi saklamanın bir yolu: yalnızca dolu hücreleri ve yerlerini tutar. | 03 |
| **DataFrame** | pandas tablosu: satırlar ve adlı sütunlar. Excel sayfası gibi. | 03 |
| **Doğrulama (validation, val)** | Ayar seçmek için ayrılan veri parçası. "Deneme sınavı." | 10 |
| **DVC** | Veri ve pipeline sürüm kontrolü. Hangi adım hangi veriden ne üretti, onu takip eder. | 17 |
| **Eğitim (fit)** | Modelin öğrendiği veri parçası. "Ders kitabı." | 10 |
| **Epoch** | Sinir ağının bütün eğitim verisini bir kez görmesi. | 18 |
| **Genome (Tag Genome)** | Her film için 1.128 etiketin her birine 0–1 arası "ne kadar uyuyor" puanı. | 08 |
| **Hibrit** | İki bilgi kaynağını (davranış + içerik) birleştiren model. | 11 |
| **Hit@10** | İlk 10 öneride en az bir beğenilen film var mı? Evet ise 1, değilse 0. | 13 |
| **İçerik benzerliği** | İki filmin konusunun, etiketlerinin benzerliği. | 11 |
| **Item (film)** | Projede "item" = film. "item-KNN" = film tabanlı KNN. | 12 |
| **Izgara araması (grid search)** | Bütün ayar kombinasyonlarını tek tek deneyip en iyisini seçmek. | 14 |
| **JSON** | İnsanın da okuyabildiği metin tabanlı veri biçimi: `{"anahtar": değer}`. | 05 |
| **k-core filtresi** | Az puanlı filmleri ve az puan vermiş kullanıcıları, kimse kalmayana kadar tekrar tekrar atmak. | 07 |
| **Kapsama (coverage)** | Önerilerde kataloğun yüzde kaçı görünüyor? | 13 |
| **KNN (K-en yakın komşu)** | Bir şeye en çok benzeyen K tane şeyi bulup onlara bakarak karar vermek. | 12 |
| **Kosinüs benzerliği** | İki vektör aynı yöne bakıyorsa 1, dik açıdaysa 0, zıt yöne bakıyorsa −1. | 04 |
| **λ (lambda)** | Büzülme gücü. `w = n / (n + λ)`. Projede λ = 100. | 11 |
| **Log (logaritma)** | "Kaçın kuvveti?" sorusu. Büyük sayıları küçültüp karşılaştırmayı kolaylaştırır. | 04 |
| **MD5** | Bir dosyanın "parmak izi". Dosya bozulduysa parmak izi değişir. | 05 |
| **MovieLens 25M** | GroupLens'in yayınladığı, 25 milyon film puanı içeren veri seti. | 01 |
| **μ (mü)** | Ortalama. μ_u = kullanıcı u'nun ortalama puanı. | 11 |
| **NDCG@10** | İlk 10 önerinin kalitesi. Beğenilen filmler ne kadar üstteyse o kadar yüksek. 0 ile 1 arası. | 13 |
| **numpy** | Python'da hızlı sayı dizileri ve matris hesapları kütüphanesi. | 03 |
| **pandas** | Python'da tablo (DataFrame) kütüphanesi. | 03 |
| **pandera** | pandas tablolarının kurallara uyup uymadığını kontrol eden kütüphane. | 07 |
| **Parquet** | Tabloları sıkıştırılmış ve hızlı okunur biçimde saklayan dosya türü. | 07 |
| **PCA** | Çok boyutlu veriyi daha az boyuta özetleme yöntemi. | 15 |
| **Pipeline (boru hattı)** | Sırayla çalışan adımlar zinciri: indir → temizle → böl → eğit → ölç. | 01 |
| **Popülerlik taban çizgisi** | Herkese en çok puanlanan filmleri öneren basit yöntem. Yenmemiz gereken rakip. | 12 |
| **Ridge regresyonu** | Doğrusal bir tahmin modeli; aşırı uyumu önlemek için katsayıları küçük tutar. | 15 |
| **Seed (tohum)** | Rastgele sayı üretecinin başlangıç değeri. Aynı tohum = her seferinde aynı "rastgele" sonuç. | 10 |
| **Seyrek matris (sparse)** | Hücrelerinin çoğu boş (0) olan matris. Puan tablosunun %98,8'i boş. | 03 |
| **Sızıntı (leakage)** | Modelin, görmemesi gereken (ör. gelecekteki) bilgiyi görmesi. Sonuçları sahte biçimde iyi gösterir. | 10 |
| **τ (tau)** | Yakınlık ağırlığının yarı ömrü gibi bir süre. Projede 365 gün: bir yıllık puanın etkisi ~%37'ye iner. | 12 |
| **Test** | En sonda bir kez bakılan veri parçası. "Final sınavı." | 10 |
| **TF-IDF** | Bir kelimenin bir metin için ne kadar ayırt edici olduğunu ölçen sayı. | 15 |
| **TMDB** | The Movie Database: film bilgileri (afiş, özet, ekip) veren site ve API. | 09 |
| **User (kullanıcı)** | Puan veren kişi. "user-KNN" = kullanıcı tabanlı KNN. | 12 |
| **Vektör** | Sıralı sayı listesi. Bir filmin puanları bir vektördür. | 04 |
| **γ (gama)** | İçerik benzerliğinin ağırlığı. Projede 0,25. | 11 |
| **z-skoru** | Bir sayının ortalamadan kaç "standart sapma" uzakta olduğu. Farklı ölçekleri karşılaştırmayı sağlar. | 16 |
