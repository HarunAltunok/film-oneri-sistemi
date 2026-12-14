"""Beş filmden ilk ona: aynı adaylarda kelime ve anlam benzerliğinin ek değeri."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import issparse
from sklearn.feature_extraction.text import TfidfVectorizer

from deneyler.anlamsal import vektor
from deneyler.bes_film import deney as base
from deneyler.coklu_ilgi import olcum as multi
from filmrec.models.metrics import paired_bootstrap

SEED = 2026
ALPHA = 0.65
BETAS = (0.1, 0.3, 1.0, 3.0)
METRICS = ("ndcg@10", "hit@10", "recall@10", "all_five")


def cohort(n_users, dev):
    pool = np.setdiff1d(np.arange(n_users), dev)
    second = np.random.default_rng(base.SEED).choice(pool, len(dev), replace=False)
    third = multi.cohorts(n_users, dev)
    pool = np.setdiff1d(pool, np.r_[second, third])
    return np.sort(np.random.default_rng(SEED).choice(pool, len(dev), replace=False))


def train():
    ratings, dev, history = base.data()
    holdout = cohort(ratings.shape[0], dev)
    for user in holdout:
        ratings.data[ratings.indptr[user]:ratings.indptr[user + 1]] = 0
    ratings.eliminate_zeros()
    assert ratings[dev].nnz == ratings[holdout].nnz == 0
    stats = {"n_users": int(np.count_nonzero(np.diff(ratings.indptr))), "n_ratings": int(ratings.nnz)}
    return base.fit(ratings), dev, history, holdout, stats


def affinity(x, ids, picks):
    sim = x[ids] @ x[picks].T
    if issparse(sim):
        sim = sim.toarray()
    return np.clip(sim.max(axis=1), 0, 1)


def rankings(ids, values, picks, features, methods):
    scores = values.sum(axis=1)
    share = values / scores[:, None]
    plans = {"hibrit": np.arange(min(base.K, len(ids))), "tekil": multi.rerank(scores, share, ALPHA)}
    bonuses = {name: affinity(x, ids, picks) for name, x in features.items()}
    for name, (kind, beta) in methods.items():
        plans[name] = multi.rerank(scores * (1 + beta * bonuses[kind]), share, ALPHA)
    return plans


def evaluate(graph, features, users, history, methods, *, mask_history=False):
    picks, truth, past = base.profiles(history, multi.read_events("test", users))
    eligible = picks.index.intersection(truth.index).sort_values()
    rows = []
    reachable = 0
    for user in eligible:
        selected = np.sort(picks.at[user])
        ids, values = multi.candidates(graph, selected, list(past.at[user]) if mask_history else [])
        plans = rankings(ids, values, selected, features, methods)
        target = truth.at[user]
        reachable += int(not target.isdisjoint(ids))
        measures = multi.measure(ids, values, np.eye(base.N), plans, target)
        for name, positions in plans.items():
            measures[name]["changed_vs_tekil"] = len(set(positions) - set(plans["tekil"]))
        rows.append(measures)
    frames = {name: pd.DataFrame([row[name] for row in rows], index=eligible) for name in rows[0]}
    results = {}
    for name, frame in frames.items():
        results[name] = frame[[*METRICS, "changed_vs_tekil"]].mean().to_dict()
        results[name]["hit_count"] = int(frame["hit@10"].sum())
    return {"n_users": len(eligible), "reachable_at_20": reachable, "results": results}, frames


def choose(results, grid, kind):
    # Her metin yönteminin en iyi pozitif dozunu sakla. Sıfır zaten tekil kolunda ölçülüyor.
    options = [name for name, (source, _) in grid.items() if source == kind]
    best = max(options, key=lambda name: results[name]["ndcg@10"])
    return grid[best]


def compare(frames, method, reference):
    a, b = frames[method], frames[reference]
    assert a.index.equals(b.index)
    delta = a["hit@10"] - b["hit@10"]
    return {
        "gained": int((delta > 0).sum()), "lost": int((delta < 0).sum()),
        **{m: paired_bootstrap(a[m], b[m], n=1000, seed=SEED) for m in METRICS},
    }


def example(graph, features, titles, chosen):
    picks = np.array([8523, 9077, 9790, 9951, 11239])
    ids, values = multi.candidates(graph, picks, [])
    plans = rankings(ids, values, picks, features, chosen)
    return {"picks": titles.loc[picks].tolist(),
            "lists": {k: titles.loc[ids[positions]].tolist() for k, positions in plans.items()}}


def main():
    texts, titles = vektor.catalog()
    path = vektor.cache_path(texts)
    features = {
        "minilm": vektor.centered(np.load(path), texts),
        "tfidf": TfidfVectorizer(stop_words="english", dtype=np.float32).fit_transform(texts),
    }
    graph, dev, history, holdout, stats = train()
    assert graph.shape == (len(texts), len(texts))
    print("Eğitim bitti", stats, flush=True)
    grid = {f"{name}_{beta}": (name, beta) for name in features for beta in BETAS}
    development, _ = evaluate(graph, features, dev, history, grid)
    chosen = {kind: choose(development["results"], grid, kind) for kind in features}
    print("Doğrulama öncesi sabitlenen ayarlar", chosen, flush=True)
    prior = pd.concat([multi.read_events(p, holdout) for p in ("fit", "val")], ignore_index=True)
    confirmation, frames = evaluate(graph, features, holdout, prior, chosen)
    for a, b in [("minilm", "tekil"), ("minilm", "tfidf"), ("tfidf", "tekil"), ("tekil", "hibrit")]:
        confirmation[f"{a}_minus_{b}"] = compare(frames, a, b)
    print("Doğrulama bitti", confirmation["results"], flush=True)
    sensitivity, frames = evaluate(graph, features, holdout, prior, chosen, mask_history=True)
    sensitivity["minilm_minus_tekil"] = compare(frames, "minilm", "tekil")
    report = {
        "seed": SEED, "hybrid": base.HYBRID, "training": stats, "pool": multi.LIMIT, "alpha": ALPHA,
        "model_revision": vektor.REVISION, "cache": path.name, "n_items": len(texts), "missing": texts.count(""),
        "development": development, "chosen_positive_beta": {k: v[1] for k, v in chosen.items()},
        "confirmation": confirmation, "all_past_hidden": sensitivity,
        "example": example(graph, features, titles, chosen),
    }
    output = Path(__file__).with_name("sonuclar.json")
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
