"""Önceden belirlenmiş 50 → 8+2 kuralını sekizinci kullanıcı grubunda ölç."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from . import aday, denge, graf, sirala

ROUNDS = 220
KEEP = 8
LIMITS = {"hit@10": -0.01, "ndcg@10": -0.0015}
FILES = ("knn.npz", "pop.npz", "light.npy", "stats.json", "lambda_gcn.txt")


def hashes(work):
    return {name: hashlib.sha256((work / name).read_bytes()).hexdigest() for name in FILES}


def write(path, data):
    path.write_text(json.dumps(data, allow_nan=False, indent=2) + "\n")


def fit(work, c, train):
    import lightgbm as lgb

    rows = aday.build(c, aday.profiles(train))["knn"]
    x, names, y, groups = sirala.train_inputs(rows, True)
    summary = dict(profiles=len(rows.ids), groups=len(groups), rows=len(y), positives=int(y.sum()))
    print(summary, flush=True)
    dataset = lgb.Dataset(x, label=y, group=groups, feature_name=names)
    model = lgb.train(sirala.PARAMS, dataset, num_boost_round=ROUNDS)
    model.save_model(str(work / "lambda_gcn.txt"))
    write(
        work / "secim.json",
        dict(
            selection="lambda_gcn",
            version=lgb.__version__,
            params=sirala.PARAMS,
            trees=ROUNDS,
            keep=KEEP,
            limits=LIMITS,
            train=summary,
            hashes=hashes(work),
        ),
    )


def load(work):
    import lightgbm as lgb

    spec = json.loads((work / "secim.json").read_text())
    if spec["hashes"] != hashes(work) or spec["keep"] != KEEP or spec["limits"] != LIMITS:
        raise ValueError("Model, graf veya karar ölçütleri değişmiş.")
    model = lgb.Booster(model_file=str(work / "lambda_gcn.txt"))
    assert model.current_iteration() == ROUNDS
    return model


def rank(model, rows):
    x, names = sirala.matrix(rows, True)
    assert names == model.feature_name()
    valid = rows.ids >= 0
    scores = np.full(rows.ids.shape, -np.inf)
    scores[valid] = model.predict(x, num_threads=4)
    order = np.argsort(-scores, axis=1, kind="stable")
    balanced = denge.complete(order, rows.parts, valid, keep=KEEP)
    assert np.array_equal(order[:, :KEEP], balanced[:, :KEEP])
    assert (np.diff(np.sort(balanced, axis=1), axis=1) > 0).all()
    return order[:, :10], balanced


def passed(delta, baseline):
    return delta["all_five_knn"]["ci_low"] > 0 and all(
        delta[k]["ci_low"] > threshold and baseline[k]["ci_low"] > 0 for k, threshold in LIMITS.items()
    )


def validate(work, c, test):
    model = load(work)
    profiles = aday.profiles(test)
    rows = aday.build(c, profiles)["knn"]
    plain, balanced = rank(model, rows)
    results, frames = {}, {}
    for key, plan in (("knn", sirala.baseline(rows)), ("lambda", plain), ("son_iki", balanced)):
        results[key], frames[key] = sirala.evaluate(rows, plan)
    delta = sirala.paired(frames["son_iki"], frames["lambda"])
    baseline = sirala.paired(frames["son_iki"], frames["knn"])
    report = dict(
        profiles=len(plain),
        changed=int((plain != balanced).any(axis=1).sum()),
        short=int(((rows.ids >= 0).sum(axis=1) < 10).sum()),
        results=results,
        vs_lambda=delta,
        vs_knn=baseline,
        passed=passed(delta, baseline),
    )
    write(work / "dogrulama.json", report)
    print(report, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("stage", choices=["fit", "test"])
    args = parser.parse_args()
    meta = json.loads((args.work / "stats.json").read_text())
    assert meta["seed"] == graf.FRESH_SEED
    _, train, _, test = graf.split(fresh=True)
    catalog = aday.Catalog(args.work)
    if args.stage == "fit":
        fit(args.work, catalog, train)
    else:
        validate(args.work, catalog, test)
