"""LambdaRank model seçimi ve saklanan kullanıcı grubunda tek değerlendirme."""

import argparse
import json
from pathlib import Path
from time import monotonic

import numpy as np
import pandas as pd

from deneyler.bes_film import deney as base
from deneyler.coklu_ilgi import olcum as multi
from filmrec.models.metrics import paired_bootstrap

from . import aday, graf

STEPS = (20, 40, 80, 140, 220, 320, 460, 650, 900)
# Havuz, LightGCN özellikleri kullanılıyor mu?
VARIANTS = {"lambda_sade": ("knn", False), "lambda_gcn": ("knn", True), "lambda_karma": ("karma", True)}
PARAMS = dict(
    objective="lambdarank",
    metric="None",
    lambdarank_truncation_level=13,
    num_leaves=15,
    min_data_in_leaf=350,
    learning_rate=0.055,
    max_bin=127,
    lambda_l2=2.0,
    seed=graf.SEED,
    num_threads=4,
    deterministic=True,
    force_col_wise=True,
    verbosity=-1,
)


def matrix(rows, light):
    columns = [i for i, col in enumerate(rows.names) if light or not col.startswith("gcn_")]
    mask = rows.ids >= 0
    return rows.x[mask][:, columns], [rows.names[i] for i in columns]


def train_inputs(rows, light):
    x, names = matrix(rows, light)
    valid = rows.ids >= 0
    lengths = valid.sum(axis=1)
    positive = rows.y.sum(axis=1)
    # Sabit etiketli listede sıralamayı öğretecek bir çift yok. Ölçümde tüm listeler tutulur.
    usable = (positive > 0) & (positive < lengths)
    use = np.repeat(usable, lengths)
    return x[use], names, rows.y[valid][use], lengths[usable]


def order_by(rows, scores):
    out = np.full(rows.ids.shape, -np.inf, dtype=float)
    out[rows.ids >= 0] = scores
    return np.argsort(-out, axis=1, kind="stable")[:, :10]


def evaluate(rows, order):
    labels = np.take_along_axis(rows.y, order, axis=1)
    found = labels.sum(axis=1)
    ideal = np.cumsum(base.DISCOUNT)[np.minimum(rows.sizes, 10) - 1]
    actual_ids = np.take_along_axis(rows.ids, order, axis=1)
    assert ((actual_ids < 0) & (labels > 0)).sum() == 0
    coverage = np.bincount(actual_ids[actual_ids >= 0])
    contributions = np.take_along_axis(rows.parts, order[:, :, None], axis=1)
    support = ((contributions > 0) & (actual_ids[:, :, None] >= 0)).any(axis=1)
    frame = pd.DataFrame(
        {
            "hit@10": (found > 0).astype(float),
            "ndcg@10": (labels @ base.DISCOUNT) / ideal,
            "recall@10": found / rows.sizes,
            "hit@50": rows.y.any(axis=1).astype(float),
            "first_hit": labels[:, 0].astype(float),
            "all_five_knn": support.all(axis=1).astype(float),
        }
    )
    stats = frame.mean().to_dict()
    stats.update(
        hit_count=int(frame["hit@10"].sum()),
        reachable=int(frame["hit@50"].sum()),
        catalog_count=int((coverage > 0).sum()),
        max_exposure=float(coverage.max() / len(frame)),
        mean_pool=float((rows.ids >= 0).sum(axis=1).mean()),
    )
    return stats, frame


def baseline(rows, c=None, seeds=None, ref=None):
    """Eski dengeleme ve karma kural. Karma puan için normalizasyon ilk KNN havuzundan."""
    ranking = np.tile(np.arange(10), (len(rows.ids), 1))
    for j, (ids, raw) in enumerate(zip(rows.ids, rows.parts, strict=True)):
        valid = ids >= 0
        parts = raw[valid]
        if c is not None:
            like = c.light[seeds[j]]
            sim = c.light @ like.mean(axis=0)
            kmax = max(float(ref.parts[j].sum(axis=1).max(initial=0)), 1e-9)
            gmax = max(float(sim.max(initial=0)), 1e-9)
            raw_sim = np.maximum(c.light[ids[valid]] @ like.T, 0)
            share = raw_sim / raw_sim.sum(axis=1, keepdims=True).clip(min=1e-12)
            parts = 0.6 * (parts / kmax) + 0.4 * share * (np.maximum(sim[ids[valid], None], 0) / gmax)
        scores = parts.sum(axis=1)
        assert (scores > 0).all()
        out = multi.rerank(scores, parts / scores[:, None], 0.65)
        ranking[j, : len(out)] = out
    return ranking


def fit(work, name, kind, light):
    import lightgbm as lgb

    train = aday.read(work, "train", kind)
    x, features, y, groups = train_inputs(train, light)
    summary = dict(profiles=len(train.ids), groups=len(groups), examples=len(y), positives=int(y.sum()))
    del train
    print(name, summary, flush=True)
    dataset = lgb.Dataset(x, label=y, group=groups, feature_name=features)
    model = lgb.train(PARAMS, dataset, num_boost_round=max(STEPS))
    dev = aday.read(work, "dev", kind)
    dev_x, _ = matrix(dev, light)
    grid = {}
    for step in STEPS:
        scores = model.predict(dev_x, num_iteration=step, num_threads=4)
        grid[step], _ = evaluate(dev, order_by(dev, scores))
    step = max(STEPS, key=lambda n: grid[n]["ndcg@10"])
    model.save_model(str(work / f"{name}.txt"), num_iteration=step)
    gains = model.feature_importance("gain", iteration=step)
    print(name, step, grid[step], flush=True)
    return dict(
        step=step,
        train=summary,
        development=grid,
        features=features,
        gain=dict(zip(features, (gains / gains.sum()).tolist(), strict=True)),
    )


def select(work):
    import lightgbm as lgb

    start = monotonic()
    study = {name: fit(work, name, *spec) for name, spec in VARIANTS.items()}
    winner = max(study, key=lambda name: study[name]["development"][study[name]["step"]]["ndcg@10"])
    result = dict(
        selection=winner,
        primary="ndcg@10",
        params=PARAMS,
        version=lgb.__version__,
        variants=study,
        training_seconds=round(monotonic() - start, 2),
    )
    print("Final öncesi seçim", winner, flush=True)
    (work / "secim.json").write_text(json.dumps(result, indent=2, allow_nan=False))


def paired(a, b):
    hit = a["hit@10"] - b["hit@10"]
    return {
        "gained": int((hit > 0).sum()),
        "lost": int((hit < 0).sum()),
        **{
            metric: paired_bootstrap(a[metric], b[metric], n=1000, seed=graf.SEED)
            for metric in ("ndcg@10", "hit@10", "recall@10", "hit@50", "all_five_knn")
        },
    }


def final(work):
    import lightgbm as lgb

    chosen = json.loads((work / "secim.json").read_text())
    winner = chosen["selection"]
    models = {name: lgb.Booster(model_file=str(work / f"{name}.txt")) for name in VARIANTS}
    for name, model in models.items():
        assert model.current_iteration() == chosen["variants"][name]["step"]
    c = aday.Catalog(work)
    _, _, _, users = graf.split()
    seeds, truth = aday.profiles(users)
    pools = aday.build(c, (seeds, truth))
    knn, mixed = pools["knn"], pools["karma"]
    results, frames = {}, {}
    plans = {
        "knn_dengeli": (knn, baseline(knn)),
        "karma_dengeli": (mixed, baseline(mixed, c, seeds, knn)),
        "knn_ham": (knn, np.tile(np.arange(10), (len(seeds), 1))),
        "populerlik": (knn, order_by(knn, c.counts[knn.ids[knn.ids >= 0]])),
    }
    for name, (kind, light) in VARIANTS.items():
        rows = pools[kind]
        x, names = matrix(rows, light)
        assert names == models[name].feature_name()
        plans[name] = (rows, order_by(rows, models[name].predict(x, num_threads=4)))
    # Ek kontrol: aynı KNN adaylarında birinci sırayı da önceki kuraldaki gibi koru.
    _, free = plans["lambda_gcn"]
    locked = np.column_stack([np.zeros(len(seeds), dtype=int), free])
    keep = np.column_stack([np.ones(len(seeds), dtype=bool), free != 0])
    plans["ilk_sabit"] = (knn, np.stack([row[mask][:10] for row, mask in zip(locked, keep, strict=True)]))
    for name, (rows, order) in plans.items():
        results[name], frames[name] = evaluate(rows, order)
    comparisons = {
        f"{a}_minus_{b}": paired(frames[a], frames[b])
        for a, b in (
            (winner, "knn_dengeli"),
            (winner, "karma_dengeli"),
            ("lambda_gcn", "lambda_sade"),
            ("lambda_karma", "lambda_gcn"),
            ("lambda_sade", "knn_dengeli"),
            (winner, "populerlik"),
            ("ilk_sabit", "knn_dengeli"),
        )
    }
    report = dict(
        graph=json.loads((work / "stats.json").read_text()),
        light=json.loads((work / "light.json").read_text()),
        selection=chosen,
        profiles=len(seeds),
        results=results,
        comparisons=comparisons,
    )
    (work / "sonuclar.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print("Final", len(seeds), winner, results, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("--final", action="store_true")
    args = parser.parse_args()
    (final if args.final else select)(args.work)
