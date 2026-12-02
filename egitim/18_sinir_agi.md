# 18 · Sinir ağı denemesi: SASRec ve HSTU (`deneyler/sinir_agi/`)

> Bu bölüm **ek bilgi**. Ana proje KNN; sinir ağı ana projenin dışında, ayrı bir deney. Sunumda kodu
> anlatılmayacak, yalnızca sonucu gösterilecek. Yine de mantığını bilmek, sorulara cevap vermeyi kolaylaştırır.

## Hedef

- KNN ile sıralı sinir ağı arasındaki temel farkı anlamak
- "Dikkat" (attention) fikrini basitçe öğrenmek
- Adil karşılaştırmanın nasıl kurulduğunu görmek

## KNN'den farkı

| | KNN | Sıralı sinir ağı |
|---|---|---|
| Neye bakar? | Hangi filmleri sevdiğine (sıra önemsiz, yalnızca yakınlık ağırlığı) | **Hangi sırayla** izlediğine |
| Soru | "Sevdiklerine en benzeyen film hangisi?" | "Bu izleme dizisinden sonra **sıradaki** film ne?" |
| Öğrenme | Benzerlikler formülle hesaplanır | Milyonlarca sayı (ağırlık) deneme-yanılmayla öğrenilir |
| Açıklama | "Çünkü X'i beğendin" | Zor |
| Donanım | Dizüstü bilgisayar | Ekran kartı (GPU) tercih edilir |

## Benzetme: Cümle tamamlama

Telefonundaki klavye "Bugün hava çok ..." yazınca "güzel" önerir. Önceki kelimelerin **sırasına** bakar.
SASRec aynısını filmlerle yapar:

> Oyuncak Hikayesi → Kayıp Balık Nemo → Yukarı Bak → **?**

Her film bir "kelime", izleme geçmişi bir "cümle".

## Dikkat (attention) nedir?

Sıradaki filmi tahmin ederken geçmişteki filmlerin hepsi aynı derecede önemli değildir. Model her geçmiş filme
bir **dikkat ağırlığı** verir: "Son izlediğin iki animasyona çok dikkat et, 5 yıl önceki korku filmine az."
Bu ağırlıkları da kendisi öğrenir.

**Nedensel maske:** Model bir konumda tahmin yaparken **gelecekteki** filmleri göremez (sınavda cevap anahtarına
bakmak gibi olurdu). `sasrec.py` dosyasındaki `yasak_maske` fonksiyonu bunu sağlar:

```python
gelecek = torch.triu(torch.ones(L, L, dtype=torch.bool), diagonal=1)
```
Üst üçgen matris: i. satırda i'den büyük sütunlar (gelecek) yasak.

## İki model

**SASRec (2018):** Dil modellerindeki Transformer mimarisinin filmlere uyarlanması. 2023'te gösterilen bir
eğitim yöntemiyle eğitiyoruz: Her adımda **13 bin filmin hepsi arasından** doğru filmi seçmeyi öğrenir
(tam softmax, **cross-entropy kaybı**).

**HSTU (Meta, 2024):** Öneri için yeniden tasarlanmış Transformer. Farkları:
- Dikkat ağırlıkları için softmax yerine SiLU kullanır.
- İki film arasında **geçen süreyi** de kullanır. Aynı gün izlenen filmler birbirini daha çok etkileyebilir.

## Eğitim döngüsü (basitçe)

```
1. 128 kullanıcının izleme dizisini al
2. Model her konumda "sıradaki film"i tahmin etsin
3. Yanlışlık miktarını (kayıp) hesapla
4. Ağırlıkları kaybı azaltacak yönde biraz değiştir   (geri yayılım + AdamW)
5. Tekrarla; bütün kullanıcılar bitince 1 "epoch" tamam
6. Her epoch sonunda doğrulamada NDCG ölç; 5 epoch iyileşme yoksa dur (erken durdurma)
```

`egit.py` dosyasındaki ilgili satırlar:
```python
h = model(X, T)                                      # gizli vektörler
logit = h[hedef] @ model.film_vektorleri().T          # her film için skor
kayip = F.cross_entropy(logit.float(), Y[hedef] - 1)  # doğru film ne kadar yüksek skor aldı?
kayip.backward()                                      # her ağırlığın kayba etkisini hesapla
opt.step()                                            # ağırlıkları güncelle
```

### Başlangıç değerinin önemi (gerçek bir hata)

İlk denemede kayıp yaklaşık 27'den başladı. Rastgele tahmin yapan bir modelin kaybı ln(13.172) ≈ 9,5 olmalıydı.
Neden? Film vektörleri çok büyük değerlerle başlatılmıştı; skorlar uç değerlere fırlıyordu. Çözüm: vektörleri
küçük başlatmak (std = 1/√boyut). Ardından kayıp 8'den başlayıp düzgünce azaldı.

## Adil karşılaştırma

Sinir ağı KNN ile **aynı** koşullarda ölçülür:
- Aynı zamana dayalı bölme
- Aynı 10.000 test kullanıcısı ve aynı 5.000 ayar kullanıcısı
- **Aynı** ölçüm fonksiyonu (`evaluate_ranking`)
- Seçim yalnızca doğrulamada; test bir kez ölçülür

Ön deneme (Mac, verinin %12'si, 6 epoch, 1.000 kullanıcı; **nihai sonuç değil**):

| | Doğrulama NDCG@10 | Test NDCG@10 |
|---|---|---|
| SASRec | 0,108 (hâlâ yükseliyordu) | 0,114 |
| HSTU | 0,120 (hâlâ yükseliyordu) | 0,127 |
| Item-KNN (aynı 1.000 kullanıcı) | — | 0,117 |


**Nihai sonuçlar** (Ahmet, RTX 5070 Ti, tam veri, 9.785 test kullanıcısı; `sonuclar/`):

| | Doğrulama NDCG@10 | Test NDCG@10 | Item-KNN ile fark (%95 GA) |
|---|---|---|---|
| **SASRec** (doğrulamaya göre seçildi) | 0,171 | **0,152** | +0,028 [+0,024, +0,033] |
| HSTU | 0,170 | 0,155 | +0,031 [+0,026, +0,035] |
| Item-KNN | — | 0,124 | — |

Sinir ağı KNN'i yaklaşık %23 geçti. Seçim doğrulamaya göre yapıldı (HSTU testte biraz daha iyi olsa da).

## Neden ana model KNN?

Sinir ağı yaklaşık %23 daha iyi sıralasa da:
1. Ödevin konusu KNN ve benzerlik analizi.
2. KNN önerisini açıklayabiliyor.
3. KNN, içerikle birleşip hiç puanı olmayan yeni filmleri önerebiliyor. Sinir ağı yalnızca eğitimde gördüğü
   filmleri bilir.
4. KNN'nin model paketi 23 MB; web sitesinde GPU'suz, anında çalışıyor.

## Kendini dene

1. KNN ile SASRec'in "soru"ları arasındaki fark ne?
2. Nedensel maske olmasaydı ne olurdu?
3. Rastgele tahmin yapan bir modelin kaybı neden ln(film sayısı) civarındadır?
4. Sinir ağının sonuçları neden KNN ile aynı ölçüm fonksiyonuyla ölçülüyor?
