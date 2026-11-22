# 04 · Gereken matematik (korkma, hepsi basit)

## Hedef

Projedeki her formülü anlamak için gereken 7 matematik fikri. Her biri bir benzetme ve küçük bir hesapla.

---

## 1. Vektör: sıralı sayı listesi

Bir filmi, onu puanlayan kişilerin puanlarıyla tarif edebiliriz:

| | Ayşe | Ali | Can |
|---|---|---|---|
| Oyuncak Hikayesi | 5 | 4 | 0 |

Oyuncak Hikayesi'nin vektörü: **a = (5, 4, 0)**. "0" = puanlamamış.

## 2. Nokta çarpım: "ne kadar aynı yöne?"

İki vektörün karşılıklı elemanlarını çarpıp toplarız.

a = (5, 4, 0), b = (4, 5, 0)

a · b = 5×4 + 4×5 + 0×0 = 20 + 20 + 0 = **40**

Benzetme: İki arkadaş aynı filmleri seviyorsa çarpımlar büyük ve pozitif olur. Biri seviyor biri sevmiyorsa
küçük kalır.

## 3. Uzunluk (norm)

Vektörün "boyu": elemanların karelerinin toplamının karekökü (Pisagor teoremi gibi).

|a| = √(5² + 4² + 0²) = √41 = **6,403**

## 4. Kosinüs benzerliği: "aradaki açı"

```
            a · b
cos(a,b) = ───────
           |a|·|b|
```

a = (5, 4, 0), b = (4, 5, 0): cos = 40 / (6,403 × 6,403) = **0,976**. Neredeyse aynı yöne bakıyorlar, çok benzer.

c = (1, 0, 5) (başka kişiler sevmiş): cos(a, c) = **0,153**. Pek benzemiyorlar.

Python'la kontrol (gerçek çıktı):
```
a.b 40 |a| 6.403 |b| 6.403 cos(a,b) 0.976 cos(a,c) 0.153
```

| Kosinüs | Anlamı | Pusula benzetmesi |
|---|---|---|
| 1 | Tamamen aynı yön | İki ok da kuzeyi gösteriyor |
| 0 | İlgisiz | Biri kuzey, biri doğu |
| −1 | Tam zıt | Biri kuzey, biri güney |

**Neden uzunluğa bölüyoruz?** Çok popüler bir film çok kişi tarafından puanlanmıştır; vektörü uzundur ve nokta
çarpımı kendiliğinden büyük çıkar. Uzunluğa bölünce yalnızca **yön** (zevk benzerliği) kalır, popülerlik
etkisi silinir.

## 5. Ortalamayı çıkarmak (merkezleme)

Ayşe cömerttir: her filme 4–5 verir. Can cimridir: en sevdiğine bile 3 verir. Ayşe'nin 4'ü "idare eder",
Can'ın 3'ü "bayıldım" demektir.

Çözüm: Her kişinin puanından **kendi ortalamasını** çıkarırız.

| | Puanlar | Ortalama | Ortalamadan sapma |
|---|---|---|---|
| Ayşe | 5, 4, 4 | 4,33 | +0,67, −0,33, −0,33 |
| Can | 3, 1, 2 | 2,00 | +1, −1, 0 |

Artık "+" = ortalamasından fazla sevdi, "−" = az sevdi. Merkezlenmiş vektörlerin kosinüsüne **adjusted
kosinüs** denir (Bölüm 11).

### Büzülmüş ortalama

Tek bir puan vermiş birinin ortalaması güvenilmez: 5 verdiyse ortalaması 5 olur, sapması 0 olur ve
hiçbir şey öğrenemeyiz. Bunu düzeltmek için ortalamayı herkesin genel ortalamasına (yaklaşık 3,5) doğru çekeriz:

```
μ_u = (puanların toplamı + λ × genel ortalama) / (puan sayısı + λ)        λ = 5
```

Tek puanı 5 olan biri: μ = (5 + 5 × 3,5) / (1 + 5) = 22,5 / 6 = **3,75**. Sapma +1,25 olur ve artık
"bu kişi bu filmi ortalamadan fazla sevdi" diyebiliriz. Bu fikri Bölüm 19'daki mini projede kendin göreceksin.

## 6. Ağırlıklı ortalama ve büzülme oranı

```
w = n / (n + λ)
```

n = kanıt miktarı (ör. iki filmi birlikte puanlayan kişi sayısı), λ = "ne kadar temkinli olayım".
λ = 100 için (gerçek çıktı):

| n (ortak izleyici) | w |
|---|---|
| 3 | 0,029 |
| 25 | 0,2 |
| 100 | 0,5 |
| 1.000 | 0,909 |
| 10.000 | 0,99 |

Az kanıt → w küçük → "bu benzerliğe pek güvenme". Çok kanıt → w ≈ 1 → "güven".

## 7. Üstel azalma: e^(−x)

Eski anılar zamanla soluklaşır. Bir puanın etkisini yaşıyla azaltırız:

```
ağırlık = exp(−yaş / τ)        τ = 365 gün
```

| Puanın yaşı (gün) | Ağırlık |
|---|---|
| 0 | 1,0 |
| 30 | 0,921 |
| 180 | 0,611 |
| 365 | 0,368 |
| 730 | 0,135 |

Bir yıllık puan etkisinin yaklaşık üçte birini korur.

## 8. Logaritma: büyük sayıları ezmek

log₂(8) = 3, çünkü 2³ = 8. Logaritma büyük sayıları küçültür:

| x | log₂(x + 1) |
|---|---|
| 0 | 0 |
| 1 | 1 |
| 1.000 | ~10 |
| 1.000.000 | ~20 |

Bir milyon, bin'in 1000 katı ama logaritmada yalnızca 2 katı. Projede iki yerde kullanılır:
- **NDCG**: 1. sıradaki isabet 2. sıradakinden daha değerli. Sıra indirimi 1/log₂(sıra + 1) (Bölüm 13).
- **TMDB oy sayısı**: 1 milyon oylu film, 1.000 oylu filmi ezmesin diye log1p(oy) kullanılır (Bölüm 16).

## 9. z-skoru: farklı ölçekleri karşılaştırmak

İki sınavın puan ölçeği farklı olabilir: biri 100, biri 10 üzerinden. Hangisinde daha başarılısın?

```
z = (değer − ortalama) / standart sapma
```

z = 0 ortalama, z = 1 "ortalamanın bir adım üstü". Yeni filmler rafında içerik skoru ile oy sayısını
toplamadan önce ikisini de z-skoruna çeviririz (Bölüm 16).

## Kendini dene

1. a = (1, 0, 1), b = (1, 1, 0) için nokta çarpımı ve kosinüsü hesapla.
2. Neden kosinüs hesaplarken uzunluğa bölüyoruz?
3. λ = 100 iken 300 ortak izleyicide w kaç olur?
4. Hiç puanı olmayan, tamamen yeni bir kullanıcının büzülmüş ortalaması ne olur?
5. τ = 365 iken 2 yıllık bir puanın ağırlığı yaklaşık kaçtır?
