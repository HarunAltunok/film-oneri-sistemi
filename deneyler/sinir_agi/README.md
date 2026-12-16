# Sinir ağı denemesi: SASRec ve HSTU

[Güncel Perde ölçümünde](../bes_sirali/SIRASIZ.md) her iki ağı da yeniden eğitmeden, eğitim dışındaki 255 kişide aynı sırasız beşlilerle değerlendirdik. Mevcut ağırlıklar ve eski doğrulama sonuçları `sonuclar/` içinde korunuyor.

Yeni eğitimlerde kullanıcı bazlı doğrulama ve test çalışır. Sıra yalnızca ağların eğitim hedefinde kullanılır.

| Model | Yıl | Fikir |
|---|---|---|
| **SASRec** (tam cross-entropy ile) | 2018 / eğitim yöntemi 2023 | Transformer, puanlama dizisini okuyup sıradaki puanlanan filmi tahmin eder |
| **HSTU** | 2024 (Meta) | Öneri için yeniden tasarlanmış Transformer; puanlamalar arasında geçen **süreyi** de kullanır |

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

Proje kökünde `dvc repro filter` ile MovieLens verisini hazırlayın. Eğitim için `data/interim/` altında `users.parquet`, `items_ml.parquet` ve `ratings.parquet` gerekir. TMDB anahtarı gerekmez.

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
- **"CUDA out of memory" hatası** alırsanız `--parti 64` ekleyin.

### 5. Karşılaştır ve sonuçları gönder

```powershell
python deneyler/sinir_agi/karsilastir.py
```

İki tam koşu tamamlanınca doğrulama NDCG@10 değerine göre seçim `sonuclar_sirasiz/secim.json` dosyasına yazılır. Yeni sonuçlar dağıtım ağırlıklarının üzerine yazılmaz.

## Doğrulama ve test

- En az altı farklı 4+ puanı olanlardan 5.000 doğrulama ve 10.000 test kullanıcısı seçilir. Bu kişilerin hiçbir kaydı eğitime girmez. Küçük denemede sayılar 100 ve 200 olur.
- Diğer kişilerin puanlama dizileriyle eğitim yapılır. Doğrulama ve test için kişi başına bir sabit rastgele beşli seçilir. Diğer 4+ filmler hedeftir. Beş seçim hariç tüm katalog sıralanır. Puanlama tarihleri ölçüme girmez.
- İki ağ da 120 dizilişi ortalar. HSTU’ya süre farkı sıfır verilir. Item-KNN aynı eğitim grubundan kurulur ve beş seçimin komşuluk puanlarını eşit ağırlıkla toplar.
- Erken durdurma doğrulama NDCG@10 ile yapılır. En iyi tur yüklenip test bir kez ölçülür.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `sasrec.py` | SASRec modeli ve ortak dikkat maskesi |
| `hstu.py` | HSTU modeli (SiLU dikkat, göreli konum ve zaman eğilimi, kapılı çıkış) |
| `egit.py` | Veri hazırlama, eğitim, erken durdurma, test ve Item-KNN karşılaştırması |
| `karsilastir.py` | İki modeli yan yana koyar, doğrulamaya göre seçer |
| `test_modeller.py` | Birim testleri: çıktı boyutu, NaN yok, gelecek görülmüyor, hedef bir adım kaydırılmış (`pytest deneyler/sinir_agi`) |

## Arşiv · Eski zaman sıralı değerlendirme

### Ön deneme (Mac, verinin %12'si, 6 epoch, 1.000 test kullanıcısı)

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
