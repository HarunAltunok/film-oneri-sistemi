"""Keşif analizi: mevcut 20 adaya beş film eklemek hangi hedefleri erişilebilir kılar?"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from deneyler.anlamsal import anlamsal as exp
from deneyler.anlamsal import vektor

EXTRA = 5
LIMITS = (20, 25, 50)


def top(scores, excluded, count):
    """Eşitlikte küçük film kimliği önce gelir. Pozitif skoru olmayanı ekleme."""
    ids = np.flatnonzero(scores > 0)
    ids = np.setdiff1d(ids, excluded, assume_unique=False)
    return ids[np.argsort(-scores[ids], kind="stable")[:count]]


def neighbors(x, selected):
    # Her seçimde en fazla 25 film elenecek. İlk 30 komşu birleşik ilk beş için yeterli.
    result = {}
    for start in range(0, len(selected), 64):
        batch = selected[start:start + 64]
        sim = x[batch] @ x.T
        if hasattr(sim, "toarray"):
            sim = sim.toarray()
        for item, scores in zip(batch, sim, strict=True):
            ids = top(scores, [], exp.multi.LIMIT + exp.base.N + EXTRA)
            result[item] = (ids, scores[ids])
    return result


def expand(index, picks, current, fallback):
    scores = {}
    blocked = set(picks) | set(current)
    for p in picks:
        ids, values = index[p]
        for item, value in zip(ids, values, strict=True):
            if item not in blocked:
                scores[item] = max(scores.get(item, 0), value)
    extra = sorted(scores, key=lambda i: (-scores[i], i))[:EXTRA]
    if len(extra) < EXTRA:
        extra.extend([i for i in fallback if i not in extra and i not in blocked][:EXTRA - len(extra)])
    return extra


def wider_lists(order, values, target):
    scores = values.sum(axis=1)
    shares = values / scores[:, None]
    plans = {str(n): exp.multi.rerank(scores[:n], shares[:n], exp.ALPHA) for n in LIMITS}
    return exp.multi.measure(order, values, np.eye(exp.base.N), plans, target)


def main():
    graph, _, _, users, stats = exp.train()
    prior = pd.concat([exp.multi.read_events(p, users) for p in ("fit", "val")], ignore_index=True)
    picks, truth, _ = exp.base.profiles(prior, exp.multi.read_events("test", users))
    eligible = picks.index.intersection(truth.index).sort_values()
    selected = np.unique(np.concatenate(picks.loc[eligible].to_list()))
    texts, _ = vektor.catalog()
    indices = {
        "minilm": neighbors(vektor.centered(np.load(vektor.cache_path(texts)), texts), selected),
        "tfidf": neighbors(TfidfVectorizer(stop_words="english", dtype=np.float32).fit_transform(texts), selected),
    }
    rows = []
    sizes = []
    lists = []
    for user in eligible:
        seeds = np.sort(picks.at[user])
        values = graph[:, seeds].toarray()
        scores = values.sum(axis=1)
        wide = top(scores, seeds, max(LIMITS))
        lists.append(wider_lists(wide, values[wide], truth.at[user]))
        order = wide[:exp.multi.LIMIT + EXTRA]
        current, tail = order[:exp.multi.LIMIT], order[exp.multi.LIMIT:]
        ids, _ = exp.multi.candidates(graph, seeds, [])
        np.testing.assert_array_equal(current, ids)
        options = {"knn": tail, **{k: expand(index, seeds, current, tail) for k, index in indices.items()}}
        target = truth.at[user]
        hit = not target.isdisjoint(current)
        row = {"original": int(hit)}
        size = {}
        for key, items in options.items():
            assert len(set(items)) == len(items) and set(items).isdisjoint(np.r_[current, seeds])
            row[key] = int(hit or not target.isdisjoint(items))
            size[key] = len(current) + len(items)
        rows.append(row)
        sizes.append(size)
    frame = pd.DataFrame(rows, index=eligible)
    counts = pd.DataFrame(sizes, index=eligible)
    identical_budget = counts.eq(exp.multi.LIMIT + EXTRA).all(axis=1)
    report = {"seed": exp.SEED, "training": stats, "n_users": len(frame), "extra": EXTRA,
              "n_full_pools": int(identical_budget.sum()), "mean_size": counts.mean().to_dict(),
              "reachable": frame.sum().to_dict(), "full_only_reachable": frame[identical_budget].sum().to_dict()}
    frames = {k: pd.DataFrame([row[k] for row in lists], index=eligible) for k in lists[0]}
    report["top10"] = {}
    for k, metrics in frames.items():
        result = metrics[list(exp.METRICS)].mean().to_dict()
        result["hit_count"] = int(metrics["hit@10"].sum())
        if k != "20":
            result["minus_20"] = exp.compare(frames, k, "20")
        report["top10"][k] = result
    for key in indices:
        delta = frame[key] - frame.knn
        report[f"{key}_minus_knn"] = {
            "gained": int((delta > 0).sum()), "lost": int((delta < 0).sum()),
            **exp.paired_bootstrap(frame[key], frame.knn, n=1000, seed=exp.SEED),
        }
    print(report)
    Path(__file__).with_name("adaylar.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
