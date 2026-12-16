"""Sahne ölçümleri. Tekil profiller geçici klasörde, dosyada toplu sonuçlar."""

import os
import json
import tempfile
import subprocess
import sys
import gc
import dataclasses
from pathlib import Path
from discover import explore
import numpy as np
import lightgbm as lgb
from deneyler.bes_sirali import bagimsiz, havuz, kiyas, tek_ag
from deneyler.lambdarank import aday, dogrula, sirala
from filmrec.models.metrics import paired_bootstrap

W = Path(os.environ["W"]) / "analysis"
D = Path(os.environ["D"]) / "work"
base, cache = D / "soniki", D / "bes_sirali"
full = Path("perde/model/only_sasrec.txt")
assert dogrula.hashes(base) == json.loads(Path("perde/model/secim.json").read_text())["hashes"]
p, t, info = bagimsiz.unseen(10)
c = aday.Catalog(base)
pop = np.argsort(-c.counts, kind="stable")
n = info["eligible"]


def rows(work, picks, truth):
    np.save(work / "outside_picks.npy", picks)
    dogrula.write(work / "outside_truth.json", truth)
    subprocess.run([sys.executable, "-B", "-m", "deneyler.bes_sirali.vektor", str(work), "outside"], check=True)
    havuz.knn(c, work, "outside")
    havuz.mix(c, work, "outside")
    data = kiyas.Dataset(work, "outside")
    return tek_ag.single(c, work, "outside", data, 0)


def restrict(r, prefix):
    keep = [j for j, k in enumerate(r.names) if not k.startswith(prefix)]
    return dataclasses.replace(r, names=[r.names[j] for j in keep], x=r.x[:, :, keep])


with tempfile.TemporaryDirectory() as tmp:
    r = rows(Path(tmp), p, t)
model = lgb.Booster(model_file=str(full))
plain, balanced = dogrula.rank(model, r)
out = {}


def save(key, rr, plan):
    stats, frame, ids = kiyas.describe(rr, plan, p)
    out[key] = dict(
        hit=stats["hit@10"],
        ndcg=stats["ndcg@10"],
        titles=stats["catalog_count"],
        popular=float(np.isin(ids, pop[:132]).mean()),
        tail=int((c.counts[ids] < np.quantile(c.counts, 0.8)).any(1).sum()),
    )
    return frame.groupby(np.arange(len(p)) % n).mean(), ids


ref, ids = save("full", r, balanced)
assert round(out["full"]["hit"] * len(p)) == 1465
f, _ = save("plain", r, plain)


def compare(a, b):
    return {m: paired_bootstrap(a[m], b[m], 5000, 90463) for m in ("hit@10", "ndcg@10")}


out["plain"]["diff"] = compare(f, ref)

test = explore(c, r, model, balanced)
f, _ = save("explore", r, test)
out["explore"].update(diff=compare(f, ref), changed=int((test[:, -1] != balanced[:, -1]).sum()))
choices = np.stack([pop[:15][~np.isin(pop[:15], q)][:10] for q in p])
yt = aday.labels(choices, t)
out["pop"] = float(yt.any(1).mean())
# İlk çekilişte her biri binden çok puan alan beş film ve ilk onda yalnızca bir 4+ hedef.
for s, q, tr in zip(p[:n], ids[:n], t[:n], strict=True):
    matched = [int(x) for x in q if x in tr]
    if len(matched) == 1 and (c.counts[s] > 1000).all():
        others = [int(x) for x in q if x not in tr]
        options = sorted([matched[0]] + others[:3])
        out["quiz"] = dict(seed=s.tolist(), options=options, ai=int(q[0]), answer=matched[0])
        break
print(out, flush=True)
dogrula.write(W / "audit.json", out)
train = tek_ag.single(c, cache, "train", kiyas.Dataset(cache, "train"), 0)
for key, prefix in [("noText", ("ozet_",)), ("noGCN", ("gcn_",)), ("neither", ("ozet_", "gcn_"))]:
    small = restrict(train, prefix)
    x, names, y, g = sirala.train_inputs(small, True)
    assert len(g) == 23238
    data = lgb.Dataset(x, label=y, group=g, feature_name=names)
    m = lgb.train(sirala.PARAMS, data, num_boost_round=220)
    rr = restrict(r, prefix)
    _, plan = dogrula.rank(m, rr)
    frame, _ = save(key, rr, plan)
    out[key].update(diff=compare(frame, ref), width=len(names))
    print(key, out[key], flush=True)
    dogrula.write(W / "audit.json", out)
    del small, x, data, m
    gc.collect()
