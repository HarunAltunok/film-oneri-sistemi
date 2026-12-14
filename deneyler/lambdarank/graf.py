"""Beş seçimli sıralama deneyi için birbirinden bağımsız kullanıcı grupları."""

import argparse
import json
from pathlib import Path
from time import monotonic

import numpy as np
import pandas as pd
from scipy import sparse

from deneyler.bes_film import deney as base
from deneyler.lightgcn import paket, veri
from filmrec.config import INTERIM, PROCESSED

SEED = 70463
FRESH_SEED = 80463
ROUNDS = 3


def groups(n, original, *, fresh=False):
    # Önceki altı grubun çekilişini aynı sırayla yinele. Yedinci grup ilk kez ölçülür.
    pool = np.setdiff1d(np.arange(n), original)
    draws = [np.sort(original)]
    for seed in (42, 463, 2026, 120463, veri.SEED, SEED):
        chosen = np.sort(np.random.default_rng(seed).choice(pool, len(original), replace=False))
        draws.append(chosen)
        pool = np.setdiff1d(pool, chosen)
    if fresh:
        # Sekizinci grubu önceki yedi grubun dışında tut, graf boyutunu koru.
        chosen = np.sort(np.random.default_rng(FRESH_SEED).choice(pool, len(original), replace=False))
        pool = np.union1d(np.setdiff1d(pool, chosen), draws[6])
        draws[6] = chosen
    fit = np.sort(np.concatenate(draws[:3]))
    graph = np.sort(np.r_[pool, draws[4], draws[5]])
    ids = np.concatenate([graph, fit, draws[3], draws[6]])
    if not np.array_equal(np.sort(ids), np.arange(n)):
        raise ValueError("Gruplar ayrık değil.")
    return graph, fit, draws[3], draws[6]


def split(*, fresh=False):
    original = pd.read_parquet(PROCESSED / "eval_users.parquet")["user"].to_numpy()
    users = pd.read_parquet(INTERIM / "users.parquet", columns=["user"])
    return groups(len(users), original, fresh=fresh)


def prepare(work, *, fresh=False):
    work.mkdir(exist_ok=True, parents=True)
    graph, fit, dev, test = split(fresh=fresh)
    ratings, _, _ = base.data()
    ratings = ratings[graph].tocsr()
    ratings.sort_indices()
    counts = ratings.getnnz(axis=0)
    mean = np.asarray(ratings.sum(axis=0)).ravel() / np.maximum(counts, 1)
    likes = ratings.copy()
    likes.data[:] = likes.data >= 4
    likes.eliminate_zeros()
    stats = {
        "seed": FRESH_SEED if fresh else SEED,
        "graph_users": len(graph),
        "rank_users": len(fit),
        "dev_users": len(dev),
        "test_users": len(test),
        "ratings": int(ratings.nnz),
        "likes": int(likes.nnz),
        "group_hash": veri.digest(graph, fit, dev, test),
        "like_hash": veri.digest(likes.indptr, likes.indices),
        "movies": ratings.shape[1],
    }
    print(stats, flush=True)
    np.savez(work / "pop.npz", counts=counts, mean=mean, likes=likes.getnnz(axis=0))
    sparse.save_npz(work / "likes.npz", likes)
    (work / "stats.json").write_text(json.dumps(stats, indent=2))
    sparse.save_npz(work / "knn.npz", base.fit(ratings))
    print("KNN tamamlandı.", flush=True)


def light(work):
    import torch
    from deneyler.lightgcn import model

    config = paket.CONFIG.copy()
    torch.manual_seed(config["seed"])
    torch.set_num_threads(5)
    likes = sparse.load_npz(work / "likes.npz")
    meta = json.loads((work / "stats.json").read_text())
    assert veri.digest(likes.indptr, likes.indices) == meta["like_hash"]
    matrix = model.adjacency(likes, "cpu")
    rows = np.repeat(np.arange(likes.shape[0], dtype=np.int32), np.diff(likes.indptr))
    initial = torch.nn.Parameter(torch.empty(sum(likes.shape), config["dim"]))
    torch.nn.init.normal_(initial, std=0.1)
    opt = torch.optim.Adam([initial], lr=config["lr"])
    losses = []
    for epoch in range(1, ROUNDS + 1):
        start = monotonic()
        loss = model.train_epoch(matrix, initial, opt, likes, rows, epoch, config)
        print(epoch, loss, monotonic() - start, flush=True)
        assert np.isfinite(loss)
        losses.append(loss)
    vectors = model.item_vectors(matrix, initial, likes, config["depth"]).numpy()
    assert np.isfinite(vectors).all()
    np.save(work / "light.npy", vectors)
    (work / "light.json").write_text(json.dumps(dict(losses=losses, config=config, epochs=ROUNDS), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("--light", action="store_true")
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    if args.light:
        light(args.work)
    else:
        prepare(args.work, fresh=args.fresh)
