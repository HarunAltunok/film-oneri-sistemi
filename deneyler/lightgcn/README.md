# LightGCN · Ahmet için eğitim ve teslim

Bu koşuda beş film seçen yeni bir kullanıcıya aday üretmek için film vektörleri öğreniyoruz.
**Teslim için iki dosya yeterli.** Film vektörleri ile geliştirme sonuçlarını aynı `lightgcn` dalına gönder.
Final karşılaştırmasını Harun kendi makinesinde yapacak.

## 1. Dalı al

SASRec ve HSTU'yu çalıştırdığın mevcut repo klasöründe PowerShell aç.

```powershell
git fetch origin
git switch lightgcn
git pull --ff-only origin lightgcn
```

İlk defa indiriyorsan bunun yerine aşağıdaki komutları kullan.

```powershell
git clone --branch lightgcn https://github.com/HarunAltunok/film-oneri-sistemi.git
cd film-oneri-sistemi
```

## 2. Eğit

```powershell
python deneyler/lightgcn/baslat.py
```

- Windows'ta Python 3.11–3.13, NVIDIA GPU ve uygun sürücü kullan. Python başlatıcın `py` ise
  tüm komutlarda `python` yerine `py -3.13` yazabilirsin.
- Başlatıcı önce önceki CUDA ortamını arar. Uygun ortam bulamazsa kendi `yerel/ortam` klasörüne
  [PyTorch 2.11.0 cu128](https://pytorch.org/get-started/previous-versions/) ve proje paketini kurar.
  CPU'ya sessizce geçmez. Mevcut proje ortamı korunur.
- Beş veri dosyası hazırsa indirme yapmaz. Temiz klonda MovieLens 25M'i indirip projenin
  `download`, `filter` ve `split` adımlarını çalıştırır. TMDB anahtarı gerekmez.
  Film dizini, kullanıcı ayrımı, beğeni grafı ve doğrulama profilleri eğitimden önce kontrol edilir.
- Her epoch sonunda kayıp, Hit@50, NDCG@10, en iyi epoch ve süre yazılır. En fazla 30 epoch.
  Altı tur ilerleme olmazsa erken durur. Kesinti olursa aynı komutu tekrar çalıştır.
  Son tamamlanan epoch'tan devam eder. Tamamlanmış bir koşuyu tekrar çağırmak paketi yeniden oluşturur.
- PyTorch'un seyrek CSR desteğiyle ilgili beta uyarısı görülebilir.
  **“Doğrulandı” ve “Eğitim bitti” mesajlarını gördükten sonra** teslim adımına geç.

## 3. Sonucu gönder

```powershell
python deneyler/lightgcn/baslat.py --teslim
```

Komut paketi kontrol eder, yalnızca aşağıdaki dosyaları commit eder ve
`origin/lightgcn` dalına pushlar. GitHub'daki commit ile yerel commit eşleşince
**“Teslim doğrulandı”** mesajını ve kısa commit kodunu gösterir.

| Dosya | İçerik |
|---|---|
| `sonuc/filmler.npz` | Film dizinine göre sıralı 13.172 × 64 float32 vektör |
| `sonuc/rapor.json` | Epoch ölçümleri, en iyi epoch, veri kimliği, ayarlar ve SHA-256 |

`git add .` kullanma. Ham veri, kişisel kullanıcı vektörleri, optimizer ve deneme çıktıları
gönderilmez. Eğitim kaydı `yerel/egitim.pt` içinde kalır. Ağ sorunu yaşanırsa teslim komutunu
yeniden çalıştırabilirsin. Uzak dal ilerlediyse veya başka commitler varsa komut durur.
Başkalarının değişikliklerinin üzerine yazmak için zorla push yapmaz.

## Sorun giderme

- **Veri eksik veya kimlik farklı.** Kök dizinde önceki sinir ağı deneyinin
  `data/interim/{users,items_ml}.parquet` ve
  `data/processed/{ratings_fit,ratings_val,eval_users}.parquet` dosyalarını kontrol et.
  Kısmi veri varsa proje ortamında `dvc repro split` ile tamamla. Bu işlem test bölümünü de
  hazırlar. LightGCN test puanlarını okumaz.
- **CUDA bulunamadı.** NVIDIA sürücüsünü ve GPU erişimini kontrol et. İndirilen ortam
  `deneyler/lightgcn/yerel/ortam` altındadır. Ana proje ortamında GPU zaten çalışıyorsa
  o ortamı aktifleştirerek komutu çalıştırabilirsin.
- **Teslim reddedildi.** Dalın `lightgcn` olduğunu ve GitHub'da yazma izni olan hesapla
  oturum açtığını kontrol et. Başka dosyalar commit için işaretliyse önce kendi işini ayır.
  Teslim için eğitim komutunu tekrar çalıştırman gerekmez.

## Harun için geri alma

```sh
git switch lightgcn
git pull --ff-only origin lightgcn
.venv/bin/python -m deneyler.lightgcn --verify
.venv/bin/python -m deneyler.lightgcn --check-data
```

`verify()` fonksiyonu vektör matrisini ve raporu döndürür. SHA-256, matris boyutu, geçerli
değerler, film eşlemesi, eğitim ayarları, durma kuralı ve en iyi epoch kontrol edilir.
`--check-data` yerel veriden aynı kimlikleri yeniden hesaplar.

## Deney protokolü

- [LightGCN](https://arxiv.org/abs/2002.02126) için 4 ve üstü puanları ikili kenar sayıyoruz.
  Eğitim kullanıcılarının fit ve val bölümlerinde 8.824.495 benzersiz kenar var.
  Üç katmanda simetrik derece normalizasyonu kullanılıyor. Başlangıç dahil dört temsilin
  ortalaması alınıyor. Her epoch tüm kenarlar karıştırılıyor. Her pozitif için o kullanıcının
  pozitif kümesi dışından bir film seçilerek BPR kaybı ve L2 cezası ile Adam adımı atılıyor.
- Orijinal 10.000 geliştirme kullanıcısı grafın dışında. Son beş 4+ fit filmi eşit ağırlıkta,
  hedefler son fit zamanından kesinlikle sonra 4+ puan alan val filmleri.
  Bu koşulları 8.330 profil sağlıyor. En yüksek Hit@50 seçiliyor. Eşitlikte yüksek NDCG@10,
  yine eşitse erken epoch tercih ediliyor.
- Yeni kullanıcı için seçilen beş filmin birim vektörlerinin ortalamasıyla adayları sıralıyoruz.
  Seçilenleri ve eğitimde hiç pozitif almamış 10 filmi dışarıda tutuyoruz. Sıfır vektör
  eksik sinyal anlamına gelir. Tümü eksikse uygulamada KNN'ye dönülmesi gerekir.
- Önceki beş grubun dışında tohum 60463 ile ayrılan 10.000 kişinin puanları eğitime ve
  model seçimine girmez. `veri.split(n, dev)` yerel KNN karşılaştırması için aynı eğitim ve
  final gruplarını döndürür. Bu aşamada raporlanan skorlar yalnızca geliştirme ölçümleridir.

Proje ortamında isteğe bağlı kontroller aşağıdadır. Küçük CPU koşusu Git'e girmeyen
`yerel/deneme` klasörüne yazar ve teslim komutu bu paketi kabul etmez.

```sh
python -m deneyler.lightgcn --smoke
python -m pytest -q deneyler/lightgcn
```
