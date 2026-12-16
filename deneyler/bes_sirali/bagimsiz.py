"""Dondurulmuş modelleri filmrec puan matrisine girmeyen profillerde karşılaştır."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from deneyler.sinir_agi.besli import SEED, draw, favorites
from deneyler.lambdarank import aday, dogrula
from filmrec.config import INTERIM, RAW_DIR
from filmrec.models.metrics import paired_bootstrap

from . import havuz, kiyas


def unseen(repeats=1):
    known = pd.read_parquet(INTERIM / "users.parquet", columns=["userId"]).userId
    items = pd.read_parquet(INTERIM / "items_ml.parquet", columns=["movieId", "item"])
    with pd.read_csv(RAW_DIR / "ratings.csv", usecols=["userId", "movieId", "rating"], chunksize=1_000_000) as reader:
        raw = pd.concat([chunk[~chunk.userId.isin(known)] for chunk in reader], ignore_index=True)
    events = raw.merge(items, on="movieId", validate="many_to_one").rename(columns={"userId": "user"})
    groups = favorites(events)
    assert set(groups).isdisjoint(known)
    draws = [draw(groups, SEED + j) for j in range(repeats)]
    info = dict(
        outside=raw.userId.nunique(),
        in_catalog=events.user.nunique(),
        eligible=len(groups),
        repeats=repeats,
        seed=SEED,
        threshold=4,
        mean_targets=float(np.mean([len(g) - 5 for g in groups.values()])),
    )
    return np.vstack([p for p, _ in draws]), [t for _, truth in draws for t in truth], info


def summarize(frames, info):
    # Her çekilişte kullanıcı sırası aynı. Güven aralığında örnekleme birimi kişi.
    n = info["eligible"]
    means, stats = {}, {}
    for key, frame in frames.items():
        assert len(frame) == n * info["repeats"]
        means[key] = frame.groupby(np.arange(len(frame)) % n).mean()
        stats[key] = means[key].mean().to_dict()
        stats[key]["hits_per_draw"] = frame["hit@10"].to_numpy().reshape(-1, n).sum(1).astype(int).tolist()
    pairs = [("only_sasrec", "perde"), ("mix70", "only_sasrec"), ("sasrec", "hstu")]
    delta = {
        f"{a}_minus_{b}": {
            k: paired_bootstrap(means[a][k], means[b][k], n=5000, seed=SEED) for k in ("hit@10", "ndcg@10", "recall@10")
        }
        for a, b in pairs
    }
    return dict(sample=info, stats=stats, comparisons=delta)


def evaluate(base, models, work, repeats=10):
    import lightgbm as lgb
    from .tek_ag import single

    picks, truth, info = unseen(repeats)
    print(info, flush=True)
    np.save(work / "outside_picks.npy", picks)
    dogrula.write(work / "outside_truth.json", truth)
    subprocess.run([sys.executable, "-B", "-m", "deneyler.bes_sirali.vektor", str(work), "outside"], check=True)
    c = aday.Catalog(base)
    havuz.knn(c, work, "outside")
    havuz.mix(c, work, "outside")
    data = kiyas.Dataset(work, "outside")
    previous = json.loads(Path(__file__).with_name("sonuclar.json").read_text())
    for name in havuz.NETWORKS:
        with np.load(work / f"outside_{name}.npz") as saved:
            assert str(saved["sha256"]) == previous["networks"][name]["sha256"]
    frames, hashes = {}, {}
    for i, name in enumerate(havuz.NETWORKS):
        rows = kiyas.standalone(data, i, c.knn)
        plan = np.broadcast_to(np.arange(10), (len(picks), 10))
        _, frames[name], _ = kiyas.describe(rows, plan, picks)
        hashes[name] = previous["networks"][name]["sha256"]
    for key in ("perde", "only_sasrec", "mix70"):
        if key == "perde":
            model = dogrula.load(base)
            rows = data.rows(key)
            hashes[key] = kiyas.sha(base / "lambda_gcn.txt")
            assert hashes[key] == previous["development"]["perde"]
        else:
            path = models / f"{key}.txt"
            expected = previous["models"][key] if key == "mix70" else previous["exploration"]["train"]["sasrec"]
            hashes[key] = kiyas.sha(path)
            assert hashes[key] == expected["sha256"]
            model = lgb.Booster(model_file=str(path))
            rows = data.rows(key) if key == "mix70" else single(c, work, "outside", data, 0)
        _, plan = dogrula.rank(model, rows)
        _, frames[key], _ = kiyas.describe(rows, plan, picks)
    return dict(summarize(frames, info), hashes=hashes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("models", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        result = evaluate(args.base, args.models, work)
        dogrula.write(args.out / "sirasiz.json", result)
        print(result["stats"], flush=True)
