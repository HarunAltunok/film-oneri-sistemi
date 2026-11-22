# 13 · Ölçmek (`metrics.py`, `data_io.py`)

## Hedef

- Bir öneri listesinin ne kadar iyi olduğunu **sayıyla** ölçmek: NDCG@10, Hit@10, Precision, Recall, kapsama
- İki model arasındaki farkın **şans eseri olup olmadığını** bootstrap ile test etmek
- Ölçüm kodunu satır satır okumak

## Benzetme

Bir arkadaşın sana 10 film önerdi. Sonraki ay gerçekten izleyip beğendiğin filmlere bakıyoruz:
- Önerdiği 10 filmden kaçını gerçekten beğendin? → **Precision**
- Beğendiğin filmlerin kaçını önermişti? → **Recall**
- En az birini tutturdu mu? → **Hit**
- Tutturdukları listenin **üstünde** miydi? → **NDCG**

## "Beğendi" ne demek?

Test döneminde **4 ya da daha fazla puan** verdiği filmler (`params.yaml`: `rel_threshold: 4.0`).

---

## NDCG@10: Ana ölçütümüz

### Fikir

Listenin 1. sırasındaki isabet, 10. sıradakinden daha değerlidir; çünkü insanlar listenin üstüne bakar.
Her sıraya bir **indirim** uygularız:

```
indirim(sıra) = 1 / log₂(sıra + 1)
```

| Sıra | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| İndirim | 1,000 | 0,631 | 0,500 | 0,431 |

- **DCG** (indirimli kazanç): İsabet olan sıraların indirimlerinin toplamı.
- **IDCG** (ideal DCG): En iyi ihtimalle (bütün beğenilenler en üstte) alınabilecek DCG.
- **NDCG = DCG / IDCG** → 0 ile 1 arası.

### Elle deneyelim

Öneriler: A, B, C, D. Kullanıcının beğendikleri: B ve D.

| Sıra | Film | Beğendi mi? | İndirim | Kazanç |
|---|---|---|---|---|
| 1 | A | Hayır | 1,000 | 0 |
| 2 | B | **Evet** | 0,631 | 0,631 |
| 3 | C | Hayır | 0,500 | 0 |
| 4 | D | **Evet** | 0,431 | 0,431 |

- DCG = 0,631 + 0,431 = **1,062**
- İdeal: 2 beğenilen film 1. ve 2. sırada olsaydı → IDCG = 1,000 + 0,631 = **1,631**
- NDCG = 1,062 / 1,631 = **0,651**

Gerçek çıktı:
```
indirim [1.    0.631 0.5   0.431]
hit [0. 1. 0. 1.] DCG 1.062 IDCG 1.631 NDCG 0.651
```

### Bizim 0,124 neden "düşük" görünüyor?

13.172 filmden 10 tanesini seçip kullanıcının **gelecekte** puanlayacağı ve beğeneceği filmleri tutturmaya
çalışıyoruz. Kullanıcı çok iyi bir filmi henüz izlememiş olabilir; o zaman önerimiz "yanlış" sayılır. Önemli olan
**karşılaştırma**: popülerlik 0,073, biz 0,124.

## Diğer ölçütler

| Ölçüt | Formül | Bizim Item-KNN |
|---|---|---|
| Precision@10 | isabet sayısı / 10 | 0,095 |
| Recall@10 | isabet sayısı / beğenilen film sayısı | 0,091 |
| Hit@10 | en az bir isabet varsa 1 | 0,471 (%47) |
| Kapsama | bütün kullanıcılara önerilen farklı film sayısı / katalog | %17,8 |
| Yenilik (novelty) | önerilen filmler ne kadar az bilinen (−log₂ popülerlik) | 2,83 |
| head_share | önerilerin yüzde kaçı en popüler %20 filmden | %99 |

---

## `metrics.py` satır satır

### `topk`: En yüksek skorlu k film

```python
14 def topk(scores: np.ndarray, seen: sp.csr_matrix, k: int, allowed: np.ndarray | None = None) -> np.ndarray:
16     s = scores.astype(np.float32, copy=True)
17     s[seen.nonzero()] = -np.inf
18     if allowed is not None:
19         s[:, ~allowed] = -np.inf
20     idx = np.argpartition(-s, k - 1, axis=1)[:, :k]
21     order = np.argsort(-np.take_along_axis(s, idx, axis=1), axis=1)
22     return np.take_along_axis(idx, order, axis=1)
```
- **Satır 17:** Kullanıcının **zaten puanladığı** filmlerin skorunu −∞ yap: izlediği filmi önermeyelim.
  `seen.nonzero()` dolu hücrelerin (satır, sütun) listesi.
- **Satır 18–19:** `allowed` verildiyse (ör. yalnızca yeni filmler rafı) izin verilmeyenleri de −∞ yap.
- **Satır 20:** En büyük k skorun konumları (sırasız; hızlı).
- **Satır 21–22:** Yalnızca bu k tanesini kendi arasında büyükten küçüğe sırala. 13 bin filmi sıralamaktan çok
  daha hızlı.

### `evaluate_ranking`: Bütün ölçütler

```python
29 def evaluate_ranking(model, R_train, test, users, k=10, rel_threshold=4.0, relevant_items=None,
30                      allowed=None, batch=1000) -> dict:
37     rel = test[test["rating"] >= rel_threshold]
38     if relevant_items is not None:
39         rel = rel[np.isin(rel["item"].to_numpy(), relevant_items)]
40     rel_sets = rel.groupby("user")["item"].apply(set)
41     users = np.array([u for u in np.sort(users) if u in rel_sets.index])
```
- **Satır 37:** Testte 4+ puan verilmiş satırlar = "beğenilenler".
- **Satır 38–39:** İstenirse yalnızca belirli filmlerin isabetini say (ör. yeni film deneyinde yalnızca saklanan filmler).
- **Satır 40:** Her kullanıcının beğendiği filmlerin **kümesi** (`set`: "içinde var mı?" sorusu çok hızlı).
- **Satır 41:** Testte hiç beğendiği film olmayan kullanıcıları çıkar (onlar için NDCG tanımsız). 10.000
  kullanıcıdan 9.785'i kalıyor.

```python
42     n_items = R_train.shape[1]
43     pop = np.asarray((R_train != 0).sum(axis=0)).ravel() + 1
44     head = pop >= np.quantile(pop, 0.8)
45     disc = _dcg_discount(k)
```
- **Satır 43:** Her filmin eğitimdeki popülerliği (+1: log(0) olmasın).
- **Satır 44:** En popüler %20 film ("baş"; kalanı "kuyruk").
- **Satır 45:** İndirimler: `1 / log2([2, 3, ..., 11])`.

```python
49     for s in range(0, len(users), batch):
50         ub = users[s:s + batch]
51         recs = topk(model.score(R_train[ub], self_idx=ub), R_train[ub], k, allowed=allowed)
```
- **Satır 49–50:** Kullanıcıları 1.000'lik gruplar halinde işle (1.000 × 13.172 skor matrisi ~53 MB; hepsi
  birden 527 MB olurdu).
- **Satır 51:** Modelden skorları al, ilk 10'u seç. **Model kim olursa olsun bu satır aynı**: ortak arayüz.

```python
52         for u, r in zip(ub, recs, strict=True):
53             relevant = rel_sets[u]
54             hit = np.fromiter((i in relevant for i in r), dtype=np.float32, count=k)
55             idcg = disc[: min(len(relevant), k)].sum()
56             P.append(hit.sum() / k)
57             Rc.append(hit.sum() / len(relevant))
58             N.append(float((hit * disc).sum() / idcg))
59             H.append(float(hit.any()))
60             NOV.append(float(np.mean(-np.log2(pop[r] / R_train.shape[0]))))
61             HEAD.append(float(head[r].mean()))
62             rec_items.update(r.tolist())
```
- **Satır 54:** 10 öneri için isabet dizisi: `[0, 1, 0, 1, ...]`.
- **Satır 55:** İdeal DCG: Beğenilen film sayısı kadar (en fazla 10) indirimin toplamı.
- **Satır 56–59:** Precision, Recall, NDCG, Hit. Elle yaptığımız hesabın aynısı.
- **Satır 60:** Yenilik: Önerilen filmler ne kadar az kişinin bildiği filmler?
- **Satır 62:** Kapsama için önerilen bütün filmleri bir kümede topla.

```python
63     return {
64         f"ndcg@{k}": float(np.mean(N)), ...
66         "head_share": float(np.mean(HEAD)), "n_users": int(len(users)),
67         "per_user": pd.Series(N, index=users, name="ndcg"),
68     }
```
- **Satır 64–66:** Bütün kullanıcıların ortalaması.
- **Satır 67:** **Kullanıcı başına** NDCG de döndürülür; bootstrap için gerekli.

---

## Bootstrap: Fark gerçek mi, şans mı?

### Benzetme

İki öğrencinin 10 sınavdaki notlarını karşılaştırıyorsun; A, ortalamada B'den 5 puan önde. Ama belki şanslı
sınavlara denk geldi? Kontrol için: 10 sınavdan **rastgele, tekrar seçmeye izin vererek** 10 sınav seç ve farkı
hesapla. Bunu 1.000 kez yap. Farkların %95'i hep pozitifse A gerçekten daha iyidir.

Biz sınav yerine **kullanıcıları** yeniden örnekliyoruz. **Eşleşik** (paired): İki model aynı kullanıcılarda
karşılaştırılır.

```python
71 def paired_bootstrap(a: pd.Series, b: pd.Series, n: int = 1000, seed: int = 0) -> dict:
73     common = a.index.intersection(b.index)
74     d = (a.loc[common] - b.loc[common]).to_numpy()
75     rng = np.random.default_rng(seed)
76     means = d[rng.integers(0, len(d), size=(n, len(d)))].mean(axis=1)
77     lo, hi = np.percentile(means, [2.5, 97.5])
78     return {"diff": float(d.mean()), "ci_low": float(lo), "ci_high": float(hi),
79             "significant": bool(lo > 0 or hi < 0), "n_users": int(len(d))}
```
- **Satır 73–74:** Her iki modelde de bulunan kullanıcılar; kullanıcı başına fark (A − B).
- **Satır 76:** `rng.integers(0, len(d), size=(1000, 9785))`: 1.000 satır, her satırda 9.785 rastgele kullanıcı
  numarası (tekrar olabilir). Her satırın ortalaması = bir yeniden örneklemenin ortalama farkı. Döngü yok,
  1.000 bootstrap tek satırda.
- **Satır 77:** Bu 1.000 ortalamanın %2,5 ve %97,5 yüzdelikleri = **%95 güven aralığı**.
- **Satır 79:** Aralık sıfırı **içermiyorsa** fark anlamlı.

Gerçek sonuçlar:

| | Fark | %95 güven aralığı | Anlamlı? |
|---|---|---|---|
| Item-KNN − Popülerlik | +0,051 | [+0,048, +0,055] | Evet |
| Item-KNN − User-KNN | −0,002 | [−0,005, +0,001] | Hayır: aralık 0'ı içeriyor |

---

## `data_io.py`: Ortak yükleme

```python
13 @dataclass
14 class Splits:
15     n_users: int
16     n_items: int
17     fit: pd.DataFrame
...
26 def load_splits() -> Splits:
```
- Bütün model adımları (train, evaluate, export) aynı dosyaları okur; kod tekrarını önlemek için tek fonksiyon.

```python
41 def matrices(df, n_users, n_items):
43     u, i = df["user"].to_numpy(), df["item"].to_numpy()
44     R = sp.csr_matrix((df["rating"].to_numpy(np.float32), (u, i)), shape=(n_users, n_items))
45     T = sp.csr_matrix((df["ts"].to_numpy(np.float64), (u, i)), shape=(n_users, n_items))
```
- **Satır 44:** Puan tablosundan seyrek puan matrisi (Bölüm 3).
- **Satır 45:** **Aynı yapıda** zaman damgası matrisi (yakınlık ağırlığı için).

## Kendini dene

1. Öneriler: A, B, C. Beğenilen: yalnızca C. NDCG kaç? (İpucu: IDCG = 1.)
2. Precision ile Recall arasındaki fark ne?
3. `topk` fonksiyonunda izlenmiş filmler neden −∞ yapılıyor?
4. Bootstrap'ta güven aralığı [−0,005, +0,001] ise ne söyleyebiliriz?
5. Kullanıcı başına NDCG neden ayrıca saklanıyor?
