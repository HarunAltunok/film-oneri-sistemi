# 10 · Zamana göre bölme (`split.py`)

## Hedef

- Veriyi neden eğitim, doğrulama ve test olarak **üçe** böldüğümüzü anlamak
- **Sızıntı** (leakage) kavramını ve zamana göre bölmenin onu nasıl önlediğini öğrenmek
- `temporal_split` fonksiyonunu satır satır anlamak

## Benzetme: Sınav

| Parça | Okuldaki karşılığı | Ne için |
|---|---|---|
| **Eğitim (fit), ~%72** | Ders kitabı | Model buradan öğrenir |
| **Doğrulama (val), ~%8** | Deneme sınavları | Hangi ayarın iyi olduğuna burada karar verilir |
| **Test, ~%20** | Final sınavı | En sonda **bir kez** bakılır; raporladığımız sayılar buradan |

Final sorularını önceden görmüş bir öğrencinin 100 alması bir şey kanıtlamaz. Model de test verisini
görürse sonuçlar sahte bir şekilde iyi çıkar.

**Neden ayrıca doğrulama?** 72 ayar deneyip **test** üzerinde en iyisini seçseydik, testi bir deneme sınavına
çevirmiş olurduk. Seçim doğrulamada yapılır, test ancak en sonda bir kez açılır.

## Neden zamana göre?

Her kullanıcının puanlarını eskiden yeniye dizip şöyle keseriz:

```
[ ---------- fit ---------- | val | ---- test ---- ]
 en eski                                    en yeni
```

**Rastgele bölseydik** ne olurdu? Bir kullanıcının 2019'daki puanı eğitime, 2015'teki puanı teste düşebilirdi.
Model **geleceği görüp geçmişi tahmin ederdi**. Gerçek hayatta böyle bir şey olmaz: bir siteye bugün giren
kullanıcının yarın ne puanlayacağını bilemeyiz. Buna **sızıntı** denir ve sonuçları sahte biçimde iyi gösterir.

## Elle deneyelim

10 film puanlamış bir kullanıcı, `test_frac = 0,2`, `val_frac = 0,1`:

1. Test: en yeni %20 → 10 × 0,2 = **2 film** (sıra 8, 9)
2. Kalan: 8 film. Doğrulama: kalanın %10'u = 0,8 → aşağı yuvarla = 0 → "en az 1" kuralıyla **1 film** (sıra 7)
3. Eğitim: geri kalan **7 film** (sıra 0..6)

Gerçek çıktı (projenin fonksiyonuyla):
```
['fit', 'fit', 'fit', 'fit', 'fit', 'fit', 'fit', 'val', 'test', 'test']
```

## Kod satır satır

```python
34 def temporal_split(puanlar, test_frac, val_frac):
```
- Girdi: kullanıcıya ve zamana göre sıralı puan tablosu (filter.py böyle kaydetti). Çıktı: her satır için
  `"fit"`, `"val"` ya da `"test"` etiketi.

```python
46     toplam = puanlar["user"].map(puanlar["user"].value_counts()).to_numpy()
```
- **Satır 46:** Her satıra, o kullanıcının **toplam** puan sayısını yaz.
  - `value_counts()` → `{7: 10, 8: 25, ...}`
  - `.map(...)`: Her satırın kullanıcısını bu sözlükte arayıp sayıyı yazar. Kullanıcı 7'nin 10 satırının hepsine 10 yazılır.

```python
50     sira = puanlar.groupby("user").cumcount().to_numpy()
```
- **Satır 50:** Her satıra "bu, kullanıcının kaçıncı puanı?" (0'dan). Tablo zamana göre sıralı olduğu için
  0 = en eski, toplam − 1 = en yeni.

```python
54     n_test = np.maximum(1, np.floor(toplam * test_frac)).astype(int)
55     n_kalan = toplam - n_test
56     n_val = np.maximum(1, np.floor(n_kalan * val_frac)).astype(int)
```
- **Satır 54:** Test sayısı = toplam × 0,2, aşağı yuvarlanmış (`floor`), ama en az 1. Böylece her kullanıcının
  en az bir test puanı olur.
- **Satır 55:** Testten geriye kalan.
- **Satır 56:** Doğrulama sayısı = kalanın %10'u, en az 1.
- Bu üç satır **bütün satırlar için aynı anda** hesaplanır (döngü yok; numpy vektörleştirmesi).

```python
61     etiket = np.full(len(puanlar), "fit", dtype=object)
62     etiket[sira >= n_kalan - n_val] = "val"
63     etiket[sira >= n_kalan] = "test"
64     return pd.Series(etiket, index=puanlar.index)
```
- **Satır 61:** Herkese önce "fit" yaz.
- **Satır 62:** Son (n_val + n_test) puana "val" yaz.
- **Satır 63:** Son n_test puanın üzerine "test" yaz (val'i ezer). Örnekte: n_kalan = 8, n_val = 1 →
  sıra ≥ 7 "val", sıra ≥ 8 "test". Sonuç: 0–6 fit, 7 val, 8–9 test. ✓

## `main()` satır satır

```python
75     etiket = temporal_split(puanlar, p["test_frac"], p["val_frac"])
77     parcalar = {ad: validate(puanlar[etiket == ad].reset_index(drop=True), SPLIT) for ad in ("fit", "val", "test")}
```
- **Satır 77:** Üç parçayı ayır ve her birini veri kurallarıyla denetle. `{ad: ... for ad in ...}` sözlük üretir.

### Sızıntı kontrolü

```python
84     fit_val_sizinti = int((fit.groupby("user")["ts"].max() > val.groupby("user")["ts"].min()).sum())
85     val_test_sizinti = int((val.groupby("user")["ts"].max() > test.groupby("user")["ts"].min()).sum())
86     if fit_val_sizinti or val_test_sizinti:
87         log.error(...)
88         return 1
```
- **Satır 84:** Her kullanıcı için: "Eğitimdeki **en yeni** puan, doğrulamadaki **en eski** puandan sonra mı?"
  Eğer öyleyse zaman sırası bozulmuştur. `.sum()` = kaç kullanıcıda bozuk.
- **Satır 85:** Aynısı doğrulama–test için.
- **Satır 86–88:** Tek bir kullanıcıda bile sızıntı varsa pipeline'ı durdur. **Sonuç: 0 kullanıcı.** ✓

### Rastgele seçimler

```python
91     rng = np.random.default_rng(params()["seed"])
94     test_kullanicilari = np.sort(test["user"].unique())
95     eval_users = np.sort(rng.choice(test_kullanicilari, size=min(p["eval_users"], len(test_kullanicilari)),
96                                     replace=False))
```
- **Satır 91:** Tohumu 42 olan rastgele sayı üreteci. **Tohum sabit olduğu için her çalıştırmada aynı
  "rastgele" seçim yapılır.** Bu, sonuçların tekrar üretilebilmesi için şart.
- **Satır 95–96:** 162 bin kullanıcının hepsini test etmek çok yavaş. Bunun yerine rastgele **10.000 kişi**
  seçiyoruz (anket mantığı). `replace=False` = aynı kişi iki kez seçilmesin.

```python
100    n_film = int(puanlar["item"].max()) + 1
101    cold = np.sort(rng.choice(n_film, size=int(p["cold_item_frac"] * n_film), replace=False))
```
- **Satır 101:** Yeni film deneyi için filmlerin %5'ini (13.172 × 0,05 = **658 film**) seç. Bu filmler sonraki
  deneyde eğitimden **tamamen** çıkarılacak; model onları hiç görmemiş olacak (Bölüm 14).

## Sonuç (`reports/split/stats.json`)

| Parça | Puan | Oran |
|---|---|---|
| fit | 17.868.521 | %72,5 |
| val | 1.905.357 | %7,7 |
| test | 4.865.534 | %19,7 |
| Sızıntı | 0 kullanıcı | |

Oranlar tam %70/%10/%20 değil, çünkü aşağı yuvarlama ve "en az 1" kuralı az puanlı kullanıcılarda oranları
biraz kaydırıyor.

## Çalıştır

```bash
.venv/bin/python -m filmrec.data.split
```

## Kendini dene

1. 20 puanı olan bir kullanıcının kaç puanı test, kaçı doğrulama, kaçı eğitim olur?
2. Rastgele bölme neden "sızıntı" yaratır?
3. Ayar seçimini neden test yerine doğrulamada yapıyoruz?
4. `default_rng(42)` yerine her seferinde farklı bir tohum kullansaydık ne olurdu?
5. Sızıntı kontrolünde neden eğitimin **max**'ı ile doğrulamanın **min**'i karşılaştırılıyor?
