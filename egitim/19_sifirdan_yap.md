# 19 · Sıfırdan yap

Bu bölümde iki şey yapacaksın:
- **A.** Kütüphane kullanmadan, 50 satırlık **kendi KNN öneri sistemini** yazmak. Projenin bütün fikri bu 50 satırda.
- **B.** Gerçek projeyi baştan sona kendi bilgisayarında üretmek ve her adımda doğru yolda olduğunu kontrol etmek.

---

## A. 50 satırlık mini öneri sistemi

Yeni bir dosya aç: `mini_oneri.py`. Aşağıdaki kodu **elle yaz** (kopyala-yapıştır yapma; yazarken öğrenirsin).

```python
import math

# 1) VERI: kim hangi filme kac puan verdi
puanlar = {
    "Ayse": {"Toy": 5, "Nemo": 5, "Up": 4, "Cinnet": 1},
    "Ali":  {"Toy": 4, "Nemo": 5, "Up": 5, "Alien": 1},
    "Can":  {"Toy": 1, "Up": 2, "Alien": 5, "Cinnet": 5},
    "Ece":  {"Nemo": 1, "Alien": 4, "Cinnet": 5},
}
filmler = sorted({film for kisi in puanlar.values() for film in kisi})


# 2) ORTALAMA: genel ortalamaya dogru buzulmus
GENEL = sum(p for kisi in puanlar.values() for p in kisi.values()) / sum(len(k) for k in puanlar.values())
LAM = 5

def ortalama(kisi):
    return (sum(kisi.values()) + LAM * GENEL) / (len(kisi) + LAM)


# 3) BENZERLIK: iki filmi birlikte puanlayanlar uzerinden adjusted kosinus
def benzerlik(f1, f2):
    ust = a2 = b2 = 0.0
    for kisi in puanlar.values():
        if f1 in kisi and f2 in kisi:
            m = ortalama(kisi)
            x, y = kisi[f1] - m, kisi[f2] - m
            ust += x * y
            a2 += x * x
            b2 += y * y
    if a2 == 0 or b2 == 0:
        return 0.0
    return ust / math.sqrt(a2 * b2)


# 4) KOMSULAR: her filmin en benzer K filmi (yalnizca pozitif)
K = 2
komsular = {}
for f in filmler:
    adaylar = sorted(((benzerlik(f, g), g) for g in filmler if g != f), reverse=True)
    komsular[f] = [(b, g) for b, g in adaylar[:K] if b > 0]


# 5) ONERI: skor(aday) = toplam benzerlik * (puan - ortalama)
def oner(benim, n=3):
    m = ortalama(benim)
    skor = {}
    for aday in filmler:
        if aday in benim:
            continue
        skor[aday] = sum(b * (benim[g] - m) for b, g in komsular[aday] if g in benim)
    return sorted(skor.items(), key=lambda x: -x[1])[:n]


print("genel ortalama:", round(GENEL, 2))
for f in filmler:
    print(f, "->", [(g, round(b, 2)) for b, g in komsular[f]])
print("Toy=5, Cinnet=1 :", [(f, round(s, 2)) for f, s in oner({"Toy": 5, "Cinnet": 1})])
print("yalnizca Alien=5:", [(f, round(s, 2)) for f, s in oner({"Alien": 5})])
```

Çalıştır:
```bash
.venv/bin/python mini_oneri.py
```

Gerçek çıktı:
```
genel ortalama: 3.53
Alien -> [('Cinnet', 0.9)]
Cinnet -> [('Alien', 0.9)]
Nemo -> [('Up', 0.87), ('Toy', 0.87)]
Toy -> [('Nemo', 0.87), ('Up', 0.79)]
Up -> [('Nemo', 0.87), ('Toy', 0.79)]
Toy=5, Cinnet=1 : [('Nemo', 1.4), ('Up', 1.28), ('Alien', -2.15)]
yalnizca Alien=5: [('Cinnet', 1.11), ('Nemo', 0), ('Toy', 0)]
```

### Satır satır: Mini kod ile gerçek projenin eşleşmesi

| Mini kodda | Gerçek projede | Bölüm |
|---|---|---|
| `puanlar` sözlüğü | `data/interim/ratings.parquet` → seyrek matris R | 7, 13 |
| `ortalama()` (büzülmüş, λ = 5) | `user_means()` | 11 |
| `benzerlik()` döngüsü | `compute_components()`: matris çarpımıyla, 173 milyon çift birden | 11 |
| `komsular` (K = 2, yalnızca pozitif) | `neighbor_graph()` (K = 50) | 11 |
| `oner()` içindeki toplam | `ItemKNN.score()`: `D @ S.T` | 12 |
| `if aday in benim: continue` | `topk()`: izlenenler −∞ | 13 |
| — | Büzülme λ, içerik (Genome) γ, yakınlık τ | 11, 12 |

### Deney 1: Büzülmüş ortalamanın önemi

`ortalama` fonksiyonunu şöyle değiştir (düz ortalama):
```python
def ortalama(kisi):
    return sum(kisi.values()) / len(kisi)
```
Tekrar çalıştır. Son satır şuna döner:
```
yalnizca Alien=5: [('Cinnet', 0.0), ('Nemo', 0), ('Toy', 0)]
```
**Neden?** Tek puanı olan birinin düz ortalaması o puanın kendisidir (5). Sapma 5 − 5 = 0 olur; bütün skorlar
0'a iner. Büzülmüş ortalama (5 + 5 × 3,53) / 6 ≈ 3,78 olur; sapma ≈ +1,2 çıkar ve Cinnet önerilir. Gerçek projede siteye yeni gelen ve
tek film seçen kullanıcı için bu fark hayati.

(Not: Benzerlikler de biraz değişecek, çünkü `benzerlik()` de aynı `ortalama`yı kullanıyor.)

### Deney 2: K'yi değiştir

`K = 1` ve `K = 4` dene. K küçükse az sayıda filmin skoru olur; büyükse zayıf benzerlikler de karışır. Gerçek
projede K = 50, 100 ve 200 denendi; 50 kazandı.

### Deney 3: Kendini ekle

`puanlar` sözlüğüne kendi adınla 3–4 film ekle, sonra `oner(puanlar["Senin adın"])` çağır. Öneri değişti mi?

---

## B. Gerçek projeyi baştan sona üretmek

Her adımdan sonra **kontrol noktasındaki** sayıyı gör. Görmüyorsan bir sonraki adıma geçme.

| # | Komut | Süre (yaklaşık) | Kontrol noktası |
|---|---|---|---|
| 0 | `make setup` sonra `make test` | 2 dk | `25 passed` |
| 1 | `.venv/bin/dvc repro download` | 2–5 dk | `data/raw/ml-25m/ratings.csv` var, log'da `MD5 dogrulandi` |
| 2 | `.venv/bin/dvc repro explore` | 1 dk | `reports/explore/stats.json` içinde `"ratings": 25000095` |
| 3 | `.venv/bin/dvc repro filter` | 1 dk | log: `Bitti: {'ratings': 24639412, 'films': 13172, 'users': 162242}` |
| 4 | `.venv/bin/dvc repro catalog_ml genome` | 1 dk | log: `Genome: 13170/13172 film` |
| 5 | `.env` dosyasına `TMDB_API_KEY=...` yaz | — | (Anahtar yoksa 6. adım boş dosya yazar; proje yine çalışır ama afiş ve yeni film olmaz) |
| 6 | `.venv/bin/dvc repro merge` | 30–60 dk ilk sefer (TMDB indirmesi) | log: `Katalog: 14529 film (13172 MovieLens + 1357 yeni)` (yeni film sayısı tarihe göre değişebilir) |
| 7 | `.venv/bin/dvc repro genome_predict` | 2 dk | `reports/genome_predict/stats.json` → ensemble kosinüs ≈ 0,65 |
| 8 | `.venv/bin/dvc repro split` | 1 dk | `reports/split/stats.json` → sızıntı 0, 0 |
| 9 | `.venv/bin/dvc repro train` | 15–40 dk | `reports/train/best_params.json` → k = 50, λ = 100, γ = 0,25, τ = 365 |
| 10 | `.venv/bin/dvc repro evaluate` | 20–40 dk | `reports/evaluate/metrics.json` → Item-KNN NDCG@10 ≈ 0,124 |
| 11 | `.venv/bin/dvc repro export` | 5 dk | `models/neighbors.parquet` ≈ 726.450 satır |
| 12 | `make demo` | 5 sn | Matrix + Başlangıç + Yıldızlararası sevene: The Dark Knight, The Prestige, ... |

Ya da hepsini tek komutla: `make all` (= `dvc repro`).

> **Bellek:** Model adımları 13.172 × 13.172'lik birkaç yoğun matris kullanır (her biri ~700 MB). En az 8 GB,
> tercihen 16 GB RAM önerilir.

### Bir şeyi değiştirip sonucu gör (en iyi öğrenme yolu)

1. `params.yaml`'da `min_item_ratings: 50` değerini `100` yap.
2. `.venv/bin/dvc status` → Hangi adımların güncel olmadığını gör.
3. `make all` → Sadece etkilenen adımlar çalışır.
4. `reports/evaluate/metrics.json` → NDCG değişti mi? Film sayısı kaç oldu?
5. Geri al: `git checkout params.yaml` ve `make all`.

## Kendini dene

1. Mini koddaki `komsular` sözlüğü gerçek projede hangi fonksiyona karşılık gelir?
2. Deney 1'de neden bütün skorlar 0 oldu?
3. Mini kodda içerik benzerliği (Genome) yok. Hiç puanı olmayan yeni bir film ekleseydin ne olurdu?
4. Pipeline'da `split` adımını `filter`'dan önce çalıştırmaya çalışsan ne olur?
