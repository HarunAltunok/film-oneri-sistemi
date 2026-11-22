# 14 · Ayar arama ve değerlendirme (`train.py`, `evaluate.py`)

## Hedef

- 72 ayarın doğrulama verisinde nasıl denendiğini görmek (ızgara araması)
- Final ölçümünün (test) nasıl yapıldığını anlamak
- "Yeni film" deneyinin mantığını öğrenmek

## Benzetme: Tarif denemesi

Kek yapıyorsun: Şeker miktarı (az/orta/çok), fırın süresi (20/25/30 dk). 3 × 3 = 9 kombinasyon. Her birini
pişirip **ailene** tattırırsın (doğrulama). En iyisini seçersin. Sonra o keki **yarışmaya** götürürsün (test).
Yarışma jürisine 9 keki birden tattırıp en iyisini seçseydin bu hile olurdu.

---

## Bölüm A: `train.py`: Izgara araması

### Hangi ayarlar?

| Ayar | Denenen değerler | Anlamı |
|---|---|---|
| k | 50, 100, 200 | Kaç komşu |
| λ (shrink) | 0, 25, 100 | Büzülme gücü |
| γ (gamma) | 0, 0,25, 0,5, 1 | İçerik ağırlığı |
| τ (tau) | yok, 365 gün | Yakınlık ağırlığı |

3 × 3 × 4 × 2 = **72 deneme.** Hepsi **eğitim (fit)** verisiyle kurulup **doğrulama (val)** verisinde ölçülür.

### Kod satır satır

```python
34     p, seed = params()["model"], params()["seed"]
35     d = load_splits()
36     R, T = matrices(d.fit, d.n_users, d.n_items)
37     rng = np.random.default_rng(seed)
38     users = np.sort(rng.choice(d.eval_users, size=min(p["tune_users"], len(d.eval_users)), replace=False))
39     C = compute_components(R, d.genome, d.genome_items)
```
- **Satır 36:** **Yalnızca eğitim** puanlarından matris. Doğrulama ve test burada yok.
- **Satır 38:** Hız için 10.000 değerlendirme kullanıcısından rastgele 5.000'i.
- **Satır 39:** Üç büyük matris (S_cf, N, S_g) **bir kez** hesaplanır. 72 deneme bunları paylaşır. Bu
  tasarım sayesinde arama saatler değil dakikalar sürer.

```python
50         for k, shrink, gamma in itertools.product(g["k"], g["shrink"], g["gamma"]):
52             m = ItemKNN(C, k=k, shrink=shrink, gamma=gamma).fit(R, ts=T)
53             for tau in g["tau"]:
54                 m.tau = tau
55                 e = evaluate_ranking(m, R, d.val, users, k=p["k_eval"], rel_threshold=p["rel_threshold"])
```
- **Satır 50:** `itertools.product`: Bütün kombinasyonlar (3 × 3 × 4 = 36). İç içe 3 döngü yazmanın kısa yolu.
- **Satır 52:** Komşu grafiğini kur.
- **Satır 53–54:** τ komşu grafiğini değiştirmez, yalnızca skorlamayı değiştirir. Bu yüzden grafik bir kez
  kurulup iki τ değeriyle ölçülür (zaman tasarrufu).
- **Satır 55:** **Doğrulama** verisinde ölç (`d.val`).

```python
59                 with mlflow.start_run(run_name=f"k{k}_l{shrink}_g{gamma}_t{tau}", nested=True):
60                     mlflow.log_params({"k": k, "shrink": shrink, "gamma": gamma, "tau": tau})
61                     mlflow.log_metrics({f"val_{kk.replace('@', '_at_')}": v for kk, v in e.items()})
```
- **Satır 59–61:** Her denemeyi MLflow'a kaydet (deney defteri; Bölüm 17). Sadeleştirme adayıdır.

```python
65         grid = pd.DataFrame(rows)
66         metric = f"ndcg@{p['k_eval']}"
67         best = grid.loc[grid[metric].idxmax()].to_dict()
68         best_cf = grid[grid["gamma"] == 0].pipe(lambda x: x.loc[x[metric].idxmax()]).to_dict()
```
- **Satır 67:** En yüksek doğrulama NDCG'li satır. `idxmax()` = en büyük değerin satır numarası.
- **Satır 68:** γ = 0 (klasik KNN) arasındaki en iyi. **Adil bir karşılaştırma için** klasik modelin de en iyi
  ayarıyla yarışması gerekir.

### Sonuç (`reports/train/best_params.json`)

| | k | λ | γ | τ | Doğrulama NDCG@10 |
|---|---|---|---|---|---|
| En iyi (hibrit) | 50 | 100 | 0,25 | 365 | 0,0865 |
| En iyi klasik | 50 | 100 | 0 | 365 | 0,0862 |
| Popülerlik | | | | | 0,0502 |

En kötü ayar 0,0812, en iyisi 0,0865: **model ayarlara çok duyarlı değil.** τ = 365 her ayarda +%2,5 ile +%3,9
arası katkı sağladı.

---

## Bölüm B: `evaluate.py`: Final sınavı

### 1) Model karşılaştırması

```python
78     train = pd.concat([d.fit, d.val], ignore_index=True)
83     R, T = matrices(train, d.n_users, d.n_items)
84     C = compute_components(R, d.genome, d.genome_items)
85     models = build(C, R, T, cf, hyb, p, seed)
```
- **Satır 78:** Ayarlar seçildi; artık doğrulama verisini de öğrenmeye katabiliriz: **fit + val**.
- **Satır 85:** 5 model kur (`build`, satır 62): Popülerlik, User-KNN, klasik Item-KNN, yalnızca içerik
  (Genome), Hibrit.

```python
87     for name, m in models.items():
88         e = evaluate_ranking(m, R, d.test, users, k=K, rel_threshold=p["rel_threshold"])
89         per_user[name] = e.pop("per_user")
```
- **Satır 88:** **Test** verisinde, 10.000 kullanıcıda ölç. Testin açıldığı **tek** yer burası.
- **Satır 89:** Kullanıcı başına NDCG'yi bootstrap için ayır.

```python
95     pairs = [("Item-KNN (klasik)", "Populerlik"), ("Item-KNN (klasik)", "User-KNN"),
96              ("Hibrit-KNN", "Item-KNN (klasik)"), ("Icerik-KNN (Genome)", "Populerlik")]
97     boot = {f"{a} - {b}": paired_bootstrap(per_user[a], per_user[b], ...) for a, b in pairs}
```
- **Satır 95–97:** Dört önemli karşılaştırmanın bootstrap testi.

Sonuç:

| Model | Test NDCG@10 |
|---|---|
| Popülerlik | 0,073 |
| İçerik-KNN (yalnız Genome) | 0,062 |
| User-KNN | 0,126 |
| Item-KNN (klasik) | 0,124 |
| Hibrit-KNN | 0,124 |

Dikkat: **Yalnızca içerik** popülerlikten bile kötü (0,062). Davranış verisi çok güçlü. Hibrit bilinen filmlerde
klasikle aynı. Peki hibritin ne faydası var? Cevap aşağıda.

### 2) Yeni film deneyi

**Soru:** Hiç puanı olmayan bir filmi önerebiliyor muyuz?

**Deney:** Bölüm 10'da seçtiğimiz 658 filmin **bütün puanlarını** eğitimden sil. Model bu filmleri hiç görmemiş
olsun. Sonra testte bu filmleri beğenen kullanıcılar için, model bu filmleri "yeni filmler rafında" doğru
sıralayabiliyor mu?

```python
102    cold = d.cold_items
103    cold_mask = np.zeros(d.n_items, dtype=bool)
104    cold_mask[cold] = True
105    tr_c = train[~cold_mask[train["item"].to_numpy()]]
106    Rc, Tc = matrices(tr_c, d.n_users, d.n_items)
107    Cc = compute_components(Rc, d.genome, d.genome_items)
```
- **Satır 103–104:** 13.172 elemanlı True/False dizisi; saklanan filmler True.
- **Satır 105:** Eğitimden bu filmlerin bütün satırlarını at. `~` = "değil".
- **Satır 107:** Bileşenleri bu "eksik" veriyle yeniden hesapla. Saklanan filmlerin N değeri 0 olur, yani
  benzerlikleri tamamen içerikten gelir.

```python
111        a = evaluate_ranking(m, Rc, d.test, users, ..., relevant_items=cold)
112        b = evaluate_ranking(m, Rc, d.test, users, ..., relevant_items=cold, allowed=cold_mask)
```
- **Satır 111:** Bütün katalogda: Saklanan filmler ilk 10'a girebiliyor mu?
- **Satır 112:** Yalnızca saklanan filmler arasında sıralama ("yeni filmler rafı"). `allowed` diğer filmleri kapatır.

Sonuç:

| Model | Raf NDCG@10 |
|---|---|
| Klasik Item-KNN | **0,008** (rastgeleden farksız; puan yoksa benzerlik yok) |
| Hibrit-KNN (gerçek Genome) | **0,112** |
| Hibrit-KNN (TMDB metninden tahmini Genome) | **0,070** (Bölüm 15) |

İşte hibritin değeri: **bilinen filmlerde zarar vermiyor, yeni filmlerde yaklaşık 13 kat fark yaratıyor.**

Bütün katalogda ise saklanan filmler ilk 10'a neredeyse hiç giremiyor (recall ≈ 0). Çünkü içerik benzerliği
ölçeklendiği için davranış komşularından zayıf kalıyor. Bu yüzden sitede yeni filmler **ayrı bir rafta** gösterilir.

### 3) Ödünleşim taramaları (sadeleştirme adayı)

- `gamma_cold_sweep` (satır 121–130): Yeni filmlere daha büyük bir γ verilirse ana listeye girebilirler mi?
  Girebiliyorlar ama genel kalite düşüyor. Bulgu: Ayrı raf daha iyi.
- `new_shelf_pop_sweep` (satır 162–168): Yeni filmler rafına TMDB popülerliği eklenirse (β)? NDCG 0,070'ten
  0,087'ye çıkıyor ama **iyimser**: TMDB oy sayıları bugüne ait, 2019'daki bir kullanıcı bunları bilemezdi
  (bir tür gelecek bilgisi).

### 4) Kayıt

```python
172    table = pd.DataFrame(res).T
173    table.to_csv(OUT / "models.csv")
175    out = {"settings": ..., "test": res, "bootstrap": boot, "cold_start": cold_res, ...}
179    write_json(OUT / "metrics.json", out)
```
- Bütün sayılar `reports/evaluate/metrics.json` dosyasına yazılır. Sunumdaki ve rapordaki bütün sayılar bu
  dosyadan gelir (`ekip/sayilar.md`).

## Çalıştır

```bash
make train
```
```bash
make evaluate
```
Her biri bilgisayara göre 10–40 dakika sürebilir ve yaklaşık 4–6 GB bellek kullanır.

## Kendini dene

1. Izgara araması neden test yerine doğrulama verisinde yapılır?
2. τ için neden komşu grafiği yeniden kurulmuyor?
3. Değerlendirmede model neden fit + val ile yeniden kuruluyor?
4. Yeni film deneyinde klasik KNN neden 0,008'de kalıyor?
5. Yalnızca içerik modeli (0,062) popülerlikten (0,073) neden daha kötü olabilir?
