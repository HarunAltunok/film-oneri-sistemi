"""Beş beğenide Tag Genome gruplarıyla yeniden sıralama. Proje kökünden modül olarak çalışır."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform
from sklearn.preprocessing import normalize

from deneyler.bes_film import deney as base
from filmrec.config import PROCESSED
from filmrec.models.metrics import paired_bootstrap

HERE = Path(__file__).resolve().parent
SEED = 463
LIMIT = 20
ALPHAS = (0.15, 0.35, 0.65)
MERGE_COS = 0.50
OVERLAP_COS = 0.25


def cohorts(n_users, original):
    """İlk deneyin iki grubunu da yeni doğrulama havuzundan çıkar."""
    pool = np.setdiff1d(np.arange(n_users), original)
    previous = np.random.default_rng(base.SEED).choice(pool, len(original), replace=False)
    remaining = np.setdiff1d(pool, previous)
    new = np.random.default_rng(SEED).choice(remaining, len(original), replace=False)
    return np.sort(new)


def training_data():
    ratings, dev, history = base.data()
    holdout = cohorts(ratings.shape[0], dev)
    # İlk grubun satırları base.data içinde boşaltıldı. İkinci grubu da aynı graftan çıkar.
    for user in holdout:
        ratings.data[ratings.indptr[user]:ratings.indptr[user + 1]] = 0
    ratings.eliminate_zeros()
    assert ratings[dev].nnz == ratings[holdout].nnz == 0
    return ratings, dev, history, holdout


def read_events(part, users):
    return pd.read_parquet(PROCESSED / f"ratings_{part}.parquet", filters=[("user", "in", users.tolist())])


def vectors(n_items):
    with np.load(PROCESSED / "genome.npz") as data:
        raw = data["matrix"]
        x = np.zeros((n_items, raw.shape[1]), dtype=np.float32)
        x[data["item"]] = normalize(raw - raw.mean(axis=0))
    return x


def interests(unit):
    """Önce ortalama bağlantı ile gruplar, sonra her filme kısmi üyelikler."""
    sim = np.clip(unit @ unit.T, -1, 1)
    distances = squareform(1 - sim, checks=False)
    labels = fcluster(linkage(distances, method="average"), 1 - MERGE_COS, criterion="distance")
    # Grup numarası ilk görüldüğü sıraya göre. Çağıran filmleri kimliğe göre sıralar.
    hard = np.column_stack([labels == k for k in dict.fromkeys(labels)])
    centers = normalize(hard.T @ unit)
    weights = np.maximum(unit @ centers.T - OVERLAP_COS, 0) ** 2
    empty = weights.sum(axis=1) == 0
    weights[empty] = hard[empty]  # Genome yoksa kendi grubunda kalır.
    return hard, weights / weights.sum(axis=1, keepdims=True)


def candidates(graph, picks, exclude):
    """Web akışındaki gibi tüm seçimler aynı puanda. Sabit pozitif çarpan sıralamayı etkilemez."""
    block = graph[:, picks]
    ids = np.setdiff1d(block.indices, np.union1d(picks, exclude))
    values = block[ids].toarray()
    order = np.argsort(-values.sum(axis=1), kind="stable")[:LIMIT]
    return ids[order], values[order]


def rerank(scores, share, alpha):
    """Her turda daha önce yer verilen grupların ağırlığını kademeli azalt."""
    load = np.zeros(share.shape[1])
    available = scores.copy()
    out = []
    for step in range(min(base.K, len(scores))):
        utility = available * (share @ ((1 + load) ** -alpha))
        best = int(utility.argmax()) if step and share.shape[1] > 1 and alpha else step
        out.append(best)
        load += share[best]
        available[best] = 0
    return np.array(out, dtype=int)


def rankings(values, soft, methods):
    scores = values.sum(axis=1)
    share = values / scores[:, None]
    grouped = share @ soft
    rows = np.arange(min(len(values), base.K))
    plans = {"hibrit": rows, "ilk_20": rows.copy()}
    if len(rows) == base.K:
        plans["ilk_20"][-1] = base.alternatives(scores, values > 0)["ilk_20"]
    for name, alpha in methods.items():
        plans[name] = rerank(scores, grouped if name.startswith("genome") else share, alpha)
    return plans


def measure(ids, values, hard, plans, target):
    # Hedefler yalnızca burada okunur. Bütün yöntemler aynı etiketlerle değerlendirilir.
    hits = np.array([film in target for film in ids], dtype=float)
    ideal = base.DISCOUNT[:len(target)].sum()
    by_group = values @ hard
    dominant = by_group.argmax(axis=1)
    result = {}
    for name, positions in plans.items():
        found = hits[positions]
        used = (values[positions] > 0).any(axis=0)
        result[name] = {
            "ndcg@10": float(found @ base.DISCOUNT[:len(found)] / ideal),
            "hit@10": float(found.any()),
            "recall@10": float(found.sum() / len(target)),
            "all_five": float(used.all()),
            "all_groups_dominant": float(len(set(dominant[positions])) == hard.shape[1]),
            "changed_items": int((positions >= base.K).sum()),
        }
    return result


def evaluate(graph, x, users, history, methods, *, mask_history=False):
    picks, truth, past = base.profiles(history, read_events("test", users))
    eligible = picks.index.intersection(truth.index).sort_values()
    samples = []
    counts = []
    for user in eligible:
        selected = np.sort(picks.at[user])
        hidden = list(past.at[user]) if mask_history else []
        ids, values = candidates(graph, selected, hidden)
        hard, soft = interests(x[selected])
        plans = rankings(values, soft, methods)
        samples.append(measure(ids, values, hard, plans, truth.at[user]))
        counts.append(hard.shape[1])
    groups = np.array(counts)
    frames = {name: pd.DataFrame([s[name] for s in samples], index=eligible) for name in samples[0]}
    stats = {}
    for name, frame in frames.items():
        stats[name] = frame.mean().to_dict()
        stats[name]["all_groups_multi_only"] = float(frame.loc[groups > 1, "all_groups_dominant"].mean())
    return {
        "n_users": len(eligible), "group_counts": {str(k): int((groups == k).sum()) for k in range(1, 6)},
        "results": stats,
    }, frames


def compare(frames, method, references):
    pairs = {}
    for name in references:
        pairs[name] = {
            metric: paired_bootstrap(frames[method][metric], frames[name][metric], n=1000, seed=SEED)
            for metric in ("ndcg@10", "hit@10", "all_five", "all_groups_dominant")
        }
    return pairs


def example(graph, x, chosen):
    """Önceden belirlenen beş filmlik örnek. Ölçüme veya ayar seçimine girmez."""
    films = pd.read_parquet(PROCESSED / "films.parquet", columns=["item", "title_en", "year"])
    films = films.set_index("item").loc[np.arange(graph.shape[0])]
    sample = [("Interstellar", 2014), ("Inception", 2010), ("Shutter Island", 2010),
              ("Ratatouille", 2007), ("WALL·E", 2008)]
    selected = []
    for title, year in sample:
        matches = films.index[films.title_en.eq(title) & films.year.eq(year)]
        if len(matches) != 1:
            return {"available": False}
        selected.append(matches[0])
    picks = np.sort(selected)
    hard, soft = interests(x[picks])
    ids, values = candidates(graph, picks, [])
    plans = rankings(values, soft, chosen)
    return {
        "films": films.loc[picks, "title_en"].tolist(),
        "cosine": (x[picks] @ x[picks].T).astype(float).round(5).tolist(),
        "primary_group": (hard.argmax(axis=1) + 1).tolist(),
        "membership": soft.astype(float).round(5).tolist(),
        "lists": {k: films.loc[ids[positions], "title_en"].tolist() for k, positions in plans.items()},
    }


def run(graph, dev, history, holdout):
    x = vectors(graph.shape[0])
    grid = {f"{kind}_{a}": a for kind in ("genome", "tekil") for a in ALPHAS}
    development, _ = evaluate(graph, x, dev, history, grid)
    chosen = {}
    for kind in ("genome", "tekil"):
        keys = [k for k in grid if k.startswith(kind)]
        winner = max(keys, key=lambda k: development["results"][k]["ndcg@10"])
        chosen[kind] = grid[winner]
    print("Doğrulama öncesi seçilen ayarlar", chosen, flush=True)
    prior = pd.concat([read_events(p, holdout) for p in ("fit", "val")], ignore_index=True)
    confirmation, frames = evaluate(graph, x, holdout, prior, chosen)
    confirmation["paired_genome_minus"] = compare(frames, "genome", ("hibrit", "ilk_20", "tekil"))
    confirmation["paired_tekil_minus"] = compare(frames, "tekil", ("hibrit", "ilk_20"))
    sensitivity, _ = evaluate(graph, x, holdout, prior, chosen, mask_history=True)
    return {
        "seed": SEED, "hybrid": base.HYBRID, "n_items": graph.shape[0], "pool": LIMIT,
        "merge_cos": MERGE_COS, "overlap_cos": OVERLAP_COS, "chosen_alpha": chosen,
        "development": development, "confirmation": confirmation, "all_past_hidden": sensitivity,
        "example": example(graph, x, chosen),
    }


def main():
    ratings, dev, history, holdout = training_data()
    report = run(base.fit(ratings), dev, history, holdout)
    report["n_training_ratings"] = int(ratings.nnz)
    report["n_training_users"] = int(np.count_nonzero(np.diff(ratings.indptr)))
    path = HERE / "sonuclar.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
