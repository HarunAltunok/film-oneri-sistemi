"""LightGCN için kullanıcı ayrımı ve yalnız fit/val dosyalarından eğitim örnekleri."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

from filmrec.config import INTERIM, PROCESSED

HERE = Path(__file__).resolve().parent
LOCAL = HERE / "yerel"
OUT = HERE / "sonuc"
SEED = 60463
FILES = [INTERIM / "items_ml.parquet", INTERIM / "users.parquet",
         *(PROCESSED / f"{name}.parquet" for name in ("eval_users", "ratings_fit", "ratings_val"))]


def digest(*arrays):
    sha = hashlib.sha256()
    for a in arrays:
        sha.update(np.ascontiguousarray(a, dtype="<i4").tobytes())
    return sha.hexdigest()


def split(n, dev):
    """Önceki beş değerlendirme grubuna girmemiş altıncı grubu ayır."""
    pool = np.setdiff1d(np.arange(n), dev)
    for seed in (42, 463, 2026, 120463, SEED):
        chosen = np.sort(np.random.default_rng(seed).choice(pool, len(dev), replace=False))
        pool = np.setdiff1d(pool, chosen)
    return np.setdiff1d(np.arange(n), np.r_[dev, chosen]), chosen


def profiles(fit, val):
    # Geliştirme kullanıcıları grafın dışında. Beş seçim fit'ten, hedefler val'den.
    liked = fit[fit.rating >= 4].sort_values(["user", "ts", "item"])
    picks = liked.groupby("user").tail(5).groupby("user").item.agg(list)
    cutoff = fit.groupby("user").ts.max()
    future = val[(val.rating >= 4) & (val.ts > val.user.map(cutoff))]
    truth = future.groupby("user").item.agg(set)
    users = picks[picks.map(len) == 5].index.intersection(truth.index).sort_values()
    if not len(users):
        raise ValueError("Beş seçimli doğrulama profili bulunamadı.")
    return np.sort(np.stack(picks.loc[users]), axis=1), truth.loc[users].tolist()


@dataclass
class Data:
    likes: sparse.csr_matrix
    picks: np.ndarray
    targets: list
    info: dict


def load(smoke=False):
    missing = [f.name for f in FILES if not f.is_file()]
    if missing:
        raise FileNotFoundError(f"Eksik dosyalar {missing}. Proje kökünde dvc repro split çalıştırın.")
    items, users, eval_users = [pd.read_parquet(f) for f in FILES[:3]]
    dev = np.sort(eval_users.user.to_numpy())
    if not np.array_equal(items.item, np.arange(len(items))) or not np.array_equal(users.user, np.arange(len(users))):
        raise ValueError("Film veya kullanıcı dizinleri sıralı değil.")
    train, holdout = split(len(users), dev)
    if smoke:
        train = np.sort(np.random.default_rng(SEED).choice(train, 1024, replace=False))
        dev = dev[:256]
    index = np.full(len(users), -1, dtype=np.int32)
    index[train] = np.arange(len(train))
    if (index[holdout] >= 0).any() or (index[dev] >= 0).any():
        raise ValueError("Değerlendirme grubu eğitimde.")
    parts, edges = [], []
    for path in FILES[3:]:
        events = pd.read_parquet(path, columns=["user", "item", "rating", "ts"])
        parts.append(events[events.user.isin(dev)].copy())
        row = index[events.user.to_numpy()]
        use = (row >= 0) & (events.rating.to_numpy() >= 4)
        edges.append((row[use], events.item.to_numpy()[use]))
        del events
    u, i = (np.concatenate(v) for v in zip(*edges, strict=True))
    likes = sparse.csr_matrix((np.ones(len(u), np.float32), (u, i)), shape=(len(train), len(items)))
    if likes.nnz != len(u) or not likes.nnz or np.diff(likes.indptr).max() >= len(items):
        raise ValueError("Geçersiz veya yinelenen eğitim kenarı.")
    picks, targets = profiles(*parts)
    info = {"movies": len(items), "training_rows": len(train), "edges": int(likes.nnz),
            "active_movies": int(np.count_nonzero(likes.getnnz(axis=0))),
            "dev_profiles": len(picks), "reserved_users": len(holdout),
            "mapping": digest(items.movieId), "split": digest(users.userId, train, dev, holdout),
            "graph": digest(likes.indptr, likes.indices),
            "validation": digest(picks, [len(t) for t in targets], [i for t in targets for i in sorted(t)])}
    return Data(likes, picks, targets, info)
