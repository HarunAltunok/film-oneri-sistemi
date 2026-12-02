# Sinir ağı denemesi: SASRec ve HSTU

Bu klasör **ana projenin dışında** duran ek bir deney. Ana öneri sistemi KNN'dir (`src/filmrec/`).
Burada iki modern sıralı sinir ağı aynı veriyle ve aynı kurallarla eğitilir, ardından KNN ile karşılaştırılır:

| Model | Yıl | Fikir |
|---|---|---|
| **SASRec** (tam cross-entropy ile) | 2018 / eğitim yöntemi 2023 | Transformer, kullanıcının izleme sırasını okuyup "sıradaki film"i tahmin eder |
| **HSTU** | 2024 (Meta) | Öneri için yeniden tasarlanmış Transformer; filmler arasında geçen **süreyi** de kullanır |

Hangisinin kullanılacağına **doğrulama (val) sonucu** karar verir (`karsilastir.py`).

---

## Ahmet için adım adım

Gereken: NVIDIA RTX 5070 Ti, Python 3.12 ya da 3.13, git, yaklaşık 5 GB boş disk.
Komutlar Windows (PowerShell) için yazıldı; Linux'ta `.venv\Scripts\activate` yerine `source .venv/bin/activate` kullanın.

### 1. Projeyi al ve ortamı kur

```powershell
git clone https://github.com/HarunAltunok/film-oneri-sistemi.git
cd film-oneri-sistemi
py -3.13 -m venv .venv
.venv\Scripts\activate
```

**PyTorch'u CUDA 12.8 sürümüyle kurun.** RTX 50 serisi (Blackwell) kartlar ancak bu sürümle çalışır; düz
`pip install torch` komutu kartı tanımayabilir.

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cu128
pip install -e . dvc
```

Kartın görüldüğünü kontrol edin. Çıktıda `True` ve `NVIDIA GeForce RTX 5070 Ti` yazmalı:

```powershell
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name())"
```

### 2. Veriyi hazırla

**Yol A (önerilen):** Pipeline'ı çalıştırarak veriyi kendiniz üretin. MovieLens 25M (~250 MB) indirilir, filtrelenir ve
zamana göre bölünür. TMDB anahtarı **gerekmez**.

```powershell
dvc repro split
```

**Yol B:** Harun'dan şu 6 dosyayı (~155 MB) alıp aynı klasörlere koyun:

```
data/interim/users.parquet
data/interim/items_ml.parquet
data/processed/ratings_fit.parquet
data/processed/ratings_val.parquet
data/processed/ratings_test.parquet
data/processed/eval_users.parquet
```

İki yol da aynı dosyaları üretir; seçim tohumu (seed = 42) sabit olduğu için bölme birebir aynıdır.

### 3. Önce kısa deneme (yaklaşık 1 dakika)

```powershell
python deneyler/sinir_agi/egit.py --model sasrec --kucuk
```

Hata vermeden `Kaydedildi` satırına ulaşıyorsa kurulum tamamdır. Bu denemenin sayıları anlamsızdır, yalnızca kodun
çalıştığını gösterir.

### 4. Asıl eğitim (iki model)

```powershell
python deneyler/sinir_agi/egit.py --model sasrec
python deneyler/sinir_agi/egit.py --model hstu
```

- Her epoch sonunda bir satır yazılır: kayıp, doğrulama NDCG@10 ve süre. **Doğrulama NDCG'si yükseliyorsa her şey yolunda.**
- 5 epoch boyunca iyileşme olmazsa eğitim kendiliğinden durur (erken durdurma, en fazla 100 epoch).
- En sonda test ölçülür, ardından aynı kullanıcılarda Item-KNN hesaplanıp fark istatistiksel olarak test edilir.
  Bu son adım birkaç dakika sürer ve yaklaşık 4 GB RAM kullanır.
- **Süre:** Bizim Mac'te (M serisi işlemci) verinin %12'siyle epoch başına ~30 sn ölçtük; tam veri ~8 kat büyük.
  5070 Ti bundan hızlı olmalı. İlk epoch'un süresine bakıp toplamı tahmin edin (genelde 20–50 epoch).
- **"CUDA out of memory" hatası** alırsanız `--parti 64` ekleyin.

### 5. Karşılaştır ve sonuçları gönder

```powershell
python deneyler/sinir_agi/karsilastir.py
```

Tablo ekrana yazılır ve doğrulamaya göre seçilen model `sonuclar/secim.json` dosyasına kaydedilir.
**Harun'a şunları gönderin:**

```
deneyler/sinir_agi/sonuclar/secim.json
deneyler/sinir_agi/sonuclar/sasrec/metrics.json   ve  gecmis.csv
deneyler/sinir_agi/sonuclar/hstu/metrics.json     ve  gecmis.csv
```

`model.pt` dosyaları (model ağırlıkları, birkaç MB) git'e girmez. Web sitesinde kullanılmaları istenirse ayrıca
gönderilir.

---

## Adil karşılaştırma kuralları

KNN ile **aynı** olanlar şunlar, sayıların yan yana konabilmesi bunlara bağlı:

- Zamana dayalı bölme: her kullanıcının en eski ~%72 puanı eğitim, sonraki ~%8 doğrulama, en yeni ~%20 test.
- Aynı 10.000 test kullanıcısı ve aynı 5.000 ayar kullanıcısı.
- Aynı ölçüm fonksiyonu: `filmrec.models.metrics.evaluate_ranking`. NDCG@10 hesaplanır, puanı 4 ve üstü olan film "beğenildi" sayılır, izlenmiş filmler önerilmez.
- Model seçimi ve erken durdurma yalnızca doğrulamada yapılır. Test en sonda **bir kez** ölçülür.

Tek fark: sinir ağı yalnızca eğitim (fit) puanlarıyla eğitilir; testte kullanıcının fit + doğrulama geçmişine bakar.
KNN ise fit + doğrulama ile yeniden kurulur. Bu fark sinir ağının aleyhinedir, yani sonuçlar onun için
temkinli tarafta kalır.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `sasrec.py` | SASRec modeli ve ortak dikkat maskesi |
| `hstu.py` | HSTU modeli (SiLU dikkat, göreli konum ve zaman eğilimi, kapılı çıkış) |
| `egit.py` | Veri hazırlama, eğitim, erken durdurma, test ve Item-KNN karşılaştırması |
| `karsilastir.py` | İki modeli yan yana koyar, doğrulamaya göre seçer |
| `test_modeller.py` | Birim testleri: çıktı boyutu, NaN yok, gelecek görülmüyor, hedef bir adım kaydırılmış (`pytest deneyler/sinir_agi`) |

## Ön deneme (Mac, verinin %12'si, 6 epoch, 1.000 test kullanıcısı)

Kodun öğrendiğini doğrulamak için yapıldı. **Bunlar nihai sonuç değildir.**

| | Doğrulama NDCG@10 (6. epoch) | Test NDCG@10 |
|---|---|---|
| SASRec | 0,108 (hâlâ yükseliyordu) | 0,114 |
| HSTU | 0,120 (hâlâ yükseliyordu) | 0,127 |
| Item-KNN, aynı 1.000 kullanıcı (tam veriyle) | — | 0,117 |

**Nihai sonuçlar** (Ahmet, RTX 5070 Ti, tam veri, 9.785 test kullanıcısı; `sonuclar/`):

| | Doğrulama NDCG@10 | Test NDCG@10 | Item-KNN ile fark (%95 GA) |
|---|---|---|---|
| **SASRec** (doğrulamaya göre seçildi) | 0,171 | **0,152** | +0,028 [+0,024, +0,033] |
| HSTU | 0,170 | 0,155 | +0,031 [+0,026, +0,035] |
| Item-KNN | — | 0,124 | — |
