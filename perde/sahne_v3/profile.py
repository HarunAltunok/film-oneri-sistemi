"""Gözlenen Genome değerleri, örnekleme dağılımı ve sahne için PCA."""

from pathlib import Path
from filmrec.config import INTERIM, RAW_DIR
from deneyler.sinir_agi.besli import favorites
import json
import base64
import os
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import normalize
from deneyler.bes_sirali import bagimsiz

W = Path(os.environ["W"]) / "analysis"
tags = """85 atmosfer|127 ihanet|137 buruk son|138 tuhaflık|139 siyah beyaz|142 karamsarlık|164 İngiliz mizahı|166 kardeşlik|169 yol arkadaşlığı|182 araba takibi|191 zihin oyunları|193 karakter incelemesi|202 çocukluk|211 görüntü yönetimi|217 kapalı alan korkusu|225 Soğuk Savaş|228 renk kullanımı|229 komedi|234 büyüme hikâyesi|240 karmaşık karakterler|242 karmaşık kurgu|250 komplo|257 yolsuzluk|259 cesaret|262 mahkeme draması|266 tekinsizlik|267 suç|276 kültür çatışması|279 siberpunk|281 alaycılık|284 karanlık atmosfer|286 karanlık fantezi|288 kara mizah|290 ifadesiz mizah|298 kader|299 dedektiflik|302 diyalog ağırlığı|307 felaket|314 belgesel|322 dram|324 rüya atmosferi|334 aile içi çatışma|335 distopya|347 duygusallık|348 dünyanın sonu|350 gizemli anlatım|353 geniş oyuncu kadrosu|358 destansı anlatım|360 casusluk|367 varoluşçuluk|370 masal|374 aile bağları|376 fantastik dünya|381 yüksek tempo|382 baba ve kız|383 baba ve oğul|387 iyi hissettiren öykü|392 kara film|395 ilk temas|397 geriye dönüş|409 özgürlük|411 dostluk|419 gelecek tasviri|422 gangsterler|453 iyi ve kötü|459 gotik atmosfer|471 açgözlülük|477 suçluluk|489 mutlu son|495 hüzün|496 sıcak anlatım|497 soygun|507 tarih|521 korku|531 kimlik|534 hayal gücü|537 ölümsüzlük|539 bağımsız sinema|551 düşündüren bilimkurgu|552 yoğun anlatım|557 soruşturma|564 ironi|568 tecrit|584 adalet|601 hayat felsefesi|609 yalnızlık|613 aşk hikâyesi|614 aşk üçgeni|621 mafya|622 büyü|623 büyülü gerçekçilik|626 manipülasyon|638 tefekkür|639 melankoli|641 hafıza|667 ahlaki belirsizlik|678 çoklu hikâye|682 cinayet gizemi|685 müzikal|688 gizem|689 mitoloji|699 modern kara film|707 sessiz anlatım|714 doğrusal olmayan kurgu|715 nostalji|732 saplantı|740 örgütlü suç|764 paralel evren|765 paranoya|769 parodi|773 dönem filmi|778 felsefe|788 sürpriz dönüş|797 siyaset|802 kıyamet sonrası|804 yoksulluk|808 önyargı|822 psikolojik derinlik|828 sıra dışı karakterler|839 gerçekçilik|842 isyan|843 kefaret|849 intikam|853 yol hikâyesi|862 romantizm|869 fedakârlık|876 hiciv|888 bilimkurgu|898 kendini keşfetme|925 fiziksel komedi|929 yavaş tempo|935 toplumsal eleştiri|944 uzay yolculuğu|968 stop motion|981 stilize anlatım|988 süper kahramanlar|990 doğaüstü olaylar|994 gerçeküstücülük|997 hayatta kalma|998 gerilim|1026 zaman döngüsü|1027 zaman yolculuğu|1036 trajedi|1061 beklenmedik dostluk|1063 sıra dışı kurgu|1083 şiddet|1091 görsel ihtişam|1095 savaş|1106 western|1113 ince mizah"""
labels = {int(t.split(" ")[0]): t.split(" ", 1)[1] for t in tags.split("|")}
f = pd.read_parquet("data/processed/films.parquet").set_index("item")
m = np.load("data/processed/genome.npz")
idx = m["item"]
pred = np.load("data/processed/genome_pred.npz")
X = np.empty((len(f), 1128), dtype=float)
X[idx] = m["matrix"]
X[pred["item"]] = pred["matrix"]
assert len(np.unique(np.r_[idx, pred["item"]])) == len(f) and np.isfinite(X).all()
w = f.loc[idx, "ml_n_ratings"].to_numpy(dtype=float, copy=True)
w /= w.sum()
rng = np.random.default_rng(90463)
sel = rng.choice(len(idx), (11000, 5), p=w)
sel = idx[sel[(np.diff(np.sort(sel), axis=1) > 0).all(1)][:10000]]
assert len(sel) == 10000
codes = np.rint(4000 * np.clip(X[:, list(labels)], 0, 1)).astype("<u2")
cdf = np.sort(codes[sel].sum(1), axis=0)
example = [13149, 11229, 2614, 4939, 764]
counts = (codes[example].sum(0) > cdf).sum(0)
print(len(labels), [(list(labels.values())[j], counts[j]) for j in np.argsort(-counts)[:10]], flush=True)
pca = PCA(3, svd_solver="randomized", random_state=42).fit(X[idx])
pos = pca.transform(X)
u = normalize(X - pca.mean_)
near = u[pred["item"]] @ u[idx].T
proxies = {int(i): idx[np.argsort(-v)[:10]].tolist() for i, v in zip(pred["item"], near, strict=False)}
print(f.loc[[14099] + proxies[14099][:4], ["title_tr", "title"]])


def pack(a):
    return base64.b64encode(np.ascontiguousarray(a, dtype="<u2").tobytes()).decode()


pop = np.load(Path(os.environ["D"]) / "work/soniki/pop.npz")["counts"]
obj = dict(
    labels=list(labels.values()),
    cdf=pack(cdf),
    tags=pack(codes),
    pos=pos.round(3).tolist(),
    variance=round(100 * pca.explained_variance_ratio_.sum(), 1),
    proxies=proxies,
    pop=pop.tolist(),
)
(W / "profile.json").write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False))
# İçerik açısından tanısal kontrol. Rastgele rakipler, olumsuz geri bildirim sayılmaz.
p, t, info = bagimsiz.unseen(10)
z = normalize(u[p].mean(1))
wins = []
for v, r, q in zip(z, p, t, strict=False):
    ids = rng.choice(13172, 128)
    ids = ids[~np.isin(ids, np.r_[r, q])][:100]
    posi = u[q] @ v
    neg = u[ids] @ v
    wins.append(float((posi[:, None] > neg).mean()))
users = np.mean(np.reshape(wins, (10, 255)), 0)
bounds = np.quantile(rng.choice(users, (5000, 255)).mean(1), [0.025, 0.975])
(W / "check.json").write_text(json.dumps(dict(win=users.mean(), ci=bounds.tolist())))
print(users.mean(), bounds)
# İkinci kontrol. Aynı kişinin kendi puanladığı 4 altı filmlerle karşılaştır.

known = pd.read_parquet(INTERIM / "users.parquet", columns=["userId"]).userId
items = pd.read_parquet(INTERIM / "items_ml.parquet", columns=["movieId", "item"])
with pd.read_csv(RAW_DIR / "ratings.csv", usecols=["userId", "movieId", "rating"], chunksize=1000000) as reader:
    raw = pd.concat([ch[~ch.userId.isin(known)] for ch in reader], ignore_index=True)
ev = raw.merge(items, on="movieId").rename(columns={"userId": "user"})
people = sorted(favorites(ev))
negatives = {i: g.item.to_numpy() for i, g in ev[ev.rating < 4].groupby("user")}
auc = []
for j, i in enumerate(people):
    if i not in negatives:
        continue
    vals = []
    for k in range(j, len(p), len(people)):
        diff = (u[t[k]] @ z[k])[:, None] - (u[negatives[i]] @ z[k])
        vals.append((diff > 0).mean() + 0.5 * (diff == 0).mean())
    auc.append(np.mean(vals))
auc_ci = np.quantile(rng.choice(auc, (5000, len(auc))).mean(1), [0.025, 0.975])
(W / "check.json").write_text(
    json.dumps(dict(win=users.mean(), ci=bounds.tolist(), rated_win=np.mean(auc), rated_ci=auc_ci.tolist(), n=len(auc)))
)
print(np.mean(auc), auc_ci, len(auc))
