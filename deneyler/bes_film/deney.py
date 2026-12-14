"""Beş film seçen yeni bir kullanıcı için ilk 10 öneriyi çevrimdışı karşılaştır."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from filmrec.config import INTERIM, PROCESSED
from filmrec.models.metrics import paired_bootstrap, to_csr
from filmrec.models.similarity import compute_components, neighbor_graph

HERE = Path(__file__).resolve().parent
HYBRID = dict(k=50, shrink=100, gamma=0.25)
SEED = 42
N = 5
K = 10
THRESHOLD = 4.0
DISCOUNT = 1 / np.log2(np.arange(2, K + 2))
METHODS = ("hibrit", "serbest", "ilk_20", "yuzde_90")


def data(confirm=False):
    original = pd.read_parquet(PROCESSED / "eval_users.parquet")["user"].to_numpy()
    n_users = len(pd.read_parquet(INTERIM / "users.parquet", columns=["user"]))
    users = original
    if confirm:
        pool = np.setdiff1d(np.arange(n_users), original)
        users = np.sort(np.random.default_rng(SEED).choice(pool, len(original), replace=False))
        assert not np.intersect1d(original, users).size
    previous = pd.concat([pd.read_parquet(PROCESSED / f"ratings_{name}.parquet")
                          for name in ("fit", "val")], ignore_index=True)
    held = previous.user.isin(users)
    history = previous.loc[held].copy()
    train = previous.loc[~held, ["user", "item", "rating"]]
    n_items = len(pd.read_parquet(INTERIM / "items_ml.parquet", columns=["item"]))
    ratings = to_csr(train, n_users, n_items)
    assert not ratings[users].nnz
    return ratings, users, history


def fit(ratings):
    with np.load(PROCESSED / "genome.npz") as genome:
        components = compute_components(ratings, genome["matrix"], genome["item"], chunk=512)
    return neighbor_graph(components, **HYBRID, chunk=512).tocsc()


def profiles(history, future):
    """Puan zamanları eşitse test olayını gelecekte sayma."""
    liked = history[history.rating >= THRESHOLD].sort_values(["user", "ts", "item"])
    picks = liked.groupby("user").tail(N).groupby("user").item.agg(list)
    picks = picks[picks.map(len) == N]
    cutoff = history.groupby("user").ts.max()
    later = future[(future.rating >= THRESHOLD) & (future.ts > future.user.map(cutoff))]
    truth = later.groupby("user").item.agg(set)
    past = history.groupby("user").item.agg(set)
    return picks, truth, past


def alternatives(scores, support):
    """Girdiler azalan skorda. Çıktı her yöntem için son filmin sıfır tabanlı konumu."""
    last = min(K, len(scores)) - 1
    if last < K - 1:
        return dict.fromkeys(METHODS, last)
    absent = ~support[:last].any(axis=0)
    gain = support[last:, absent].sum(axis=1)
    # İlk aday mevcut onuncu film. Eşit kazançta en yüksek skor korunur.
    near = scores[last:] >= 0.90 * scores[last]
    return {
        "hibrit": last,
        "serbest": last + int(gain.argmax()),
        "ilk_20": last + int(gain[:20 - last].argmax()),
        "yuzde_90": last + int(gain[:int(near.sum())].argmax()),
    }


def compare(graph, seeds, truth, exclude, methods=METHODS):
    # Beş seçim de 5 yıldız. Ortalamadan sapma aynı pozitif çarpan, sıralamayı değiştirmez.
    values = graph[:, seeds].toarray()
    scores = values.sum(axis=1)
    scores[list(set(seeds).union(exclude))] = 0
    candidates = np.flatnonzero(scores > 0)
    order = candidates[np.argsort(-scores[candidates], kind="stable")]
    support = values[order] > 0
    ideal = DISCOUNT[:len(truth)].sum()
    rows = {}
    positions = alternatives(scores[order], support)
    for method in methods:
        pos = positions[method]
        selected = list(range(min(len(order), K - 1)))
        if pos >= K - 1:
            selected.append(pos)
        hits = np.array([item in truth for item in order[selected]], dtype=float)
        represented = int(support[selected].any(axis=0).sum())
        rows[method] = {
            "ndcg@10": float(hits @ DISCOUNT[:len(hits)] / ideal),
            "hit@10": float(hits.any()),
            "recall@10": float(hits.sum() / len(truth)),
            "relevant_count": hits.sum(),
            "represented": represented,
            "all_five": float(represented == N),
            "original_rank": pos + 1,
        }
    return rows


def summarize(records):
    frames = {m: pd.DataFrame([r[m] for r in records]) for m in records[0]}
    base = frames["hibrit"]
    results = {}
    for method, frame in frames.items():
        changed = frame.original_rank > K
        row = frame.drop(columns="original_rank").mean().to_dict()
        row.update(changed=int(changed.sum()), short_lists=int((frame.original_rank < K).sum()))
        if method != "hibrit":
            diff = frame.relevant_count - base.relevant_count
            row["extra_relevant"] = int((diff > 0).sum())
            row["lost_relevant"] = int((diff < 0).sum())
            row["gained_hit"] = int((frame["hit@10"] > base["hit@10"]).sum())
            row["lost_hit"] = int((frame["hit@10"] < base["hit@10"]).sum())
            ranks = frame.loc[changed, "original_rank"]
            row["median_rank_if_changed"] = float(ranks.median()) if changed.any() else None
            row["paired_vs_hybrid"] = {
                metric: paired_bootstrap(frame[metric], base[metric], n=1000, seed=SEED)
                for metric in ("ndcg@10", "hit@10")
            }
        results[method] = row
    return results


def evaluate(graph, ratings, users, history, confirm=False):
    future = pd.read_parquet(PROCESSED / "ratings_test.parquet", filters=[("user", "in", users.tolist())])
    picks, truth, past = profiles(history, future)
    eligible = picks.index.intersection(truth.index).sort_values()
    report = {
        "hybrid": HYBRID, "n_items": ratings.shape[1], "n_training_ratings": int(ratings.nnz),
        "n_training_users": int(np.count_nonzero(np.diff(ratings.indptr))),
        "n_reserved": len(users), "n_five_likes": len(picks), "n_evaluated": len(eligible),
        "min_rating": THRESHOLD, "bootstrap_seed": SEED,
    }
    methods = ("hibrit", "ilk_20") if confirm else METHODS
    # Ana senaryoda yalnızca beş seçim biliniyor. İkincisi, eski puanların tamamını
    # dışarıda tutmanın sonucu değiştirip değiştirmediğini sınar.
    for label, mask_history in (("only_selected_hidden", False), ("all_past_hidden", True)):
        records = []
        for user in eligible:
            seeds = picks.at[user]
            exclude = past.at[user] if mask_history else seeds
            records.append(compare(graph, seeds, truth.at[user], exclude, methods))
        report[label] = summarize(records)
    return report


def main():
    report = {}
    for label, confirm in (("exploration", False), ("confirmation", True)):
        ratings, users, history = data(confirm)
        report[label] = evaluate(fit(ratings), ratings, users, history, confirm)
    path = HERE / "sonuclar.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
