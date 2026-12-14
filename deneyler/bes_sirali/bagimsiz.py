"""Dondurulmuş modelleri filmrec puan matrisine girmeyen profillerde karşılaştır."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from deneyler.bes_film import deney
from deneyler.lambdarank import aday, dogrula
from filmrec.config import INTERIM, RAW_DIR
from filmrec.data.split import temporal_split

from . import havuz, kiyas


def unseen():
    known = pd.read_parquet(INTERIM / "users.parquet", columns=["userId"]).userId
    items = pd.read_parquet(INTERIM / "items_ml.parquet", columns=["movieId", "item"])
    with pd.read_csv(RAW_DIR / "ratings.csv", chunksize=1_000_000) as reader:
        raw = pd.concat([chunk[~chunk.userId.isin(known)] for chunk in reader], ignore_index=True)
    events = raw.merge(items, on="movieId", validate="many_to_one").rename(
        columns={"timestamp": "ts", "userId": "user"}
    )
    events = events.sort_values(["user", "ts", "item"]).reset_index(drop=True)
    split = temporal_split(events, 0.2, 0.1)
    picks, targets, past = deney.profiles(events[split != "test"], events[split == "test"])
    users = picks.index.intersection(targets.index).sort_values()
    assert not users.isin(known).any()
    assert all(past[u].isdisjoint(targets[u]) for u in users)
    info = dict(outside=raw.userId.nunique(), in_catalog=events.user.nunique(), five=len(picks), eligible=len(users))
    return np.sort(np.stack(picks.loc[users]), axis=1), [sorted(map(int, targets[u])) for u in users], info


def evaluate(base, models, work):
    import lightgbm as lgb
    from .tek_ag import single

    picks, truth, info = unseen()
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
    stats, frames, hashes = {}, {}, {}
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
        stats[key], frames[key], ids = kiyas.describe(rows, plan, picks)
        np.save(work / f"{key}_output.npy", ids)
    delta = {key: kiyas.compare(frames["mix70"], frames[key]) for key in ("perde", "only_sasrec")}
    return dict(sample=info, stats=stats, mix_minus=delta, hashes=hashes)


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
        from .motor import measure

        result["timings"] = measure(args.base, args.models, work)
        dogrula.write(args.out / "bagimsiz.json", result)
        print(result["stats"], flush=True)
