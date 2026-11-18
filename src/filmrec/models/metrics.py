"""Degerlendirme metrikleri: ilk-K oneri kalitesi, kapsama/yenilik, RMSE ve eslesik bootstrap."""
from __future__ import annotations

import numpy as np
import pandas as pd
import scipy.sparse as sp


def to_csr(df: pd.DataFrame, n_users: int, n_items: int) -> sp.csr_matrix:
    return sp.csr_matrix((df["rating"].to_numpy(np.float32), (df["user"].to_numpy(), df["item"].to_numpy())),
                         shape=(n_users, n_items))


def topk(scores: np.ndarray, seen: sp.csr_matrix, k: int, allowed: np.ndarray | None = None) -> np.ndarray:
    """Gorulmus filmleri (ve izin verilmeyenleri) disarida birakip en yuksek k skoru dondurur (azalan)."""
    s = scores.astype(np.float32, copy=True)
    s[seen.nonzero()] = -np.inf
    if allowed is not None:
        s[:, ~allowed] = -np.inf
    idx = np.argpartition(-s, k - 1, axis=1)[:, :k]
    order = np.argsort(-np.take_along_axis(s, idx, axis=1), axis=1)
    return np.take_along_axis(idx, order, axis=1)


def _dcg_discount(k: int) -> np.ndarray:
    return 1.0 / np.log2(np.arange(2, k + 2))


def evaluate_ranking(model, R_train: sp.csr_matrix, test: pd.DataFrame, users: np.ndarray, k: int = 10,
                     rel_threshold: float = 4.0, relevant_items: np.ndarray | None = None,
                     allowed: np.ndarray | None = None, batch: int = 1000) -> dict:
    """users: degerlendirilecek kullanicilar. Ilgili film = testte puani >= esik (ve relevant_items icinde).
    allowed: (n_film,) bool maske; verilirse oneri yalnizca bu filmler arasindan yapilir ("yeni filmler" rafi).

    Donus: ortalama metrikler + 'per_user' (kullanici bazli NDCG; modeller arasi eslesik bootstrap icin).
    """
    rel = test[test["rating"] >= rel_threshold]
    if relevant_items is not None:
        rel = rel[np.isin(rel["item"].to_numpy(), relevant_items)]
    rel_sets = rel.groupby("user")["item"].apply(set)
    users = np.array([u for u in np.sort(users) if u in rel_sets.index])
    n_items = R_train.shape[1]
    pop = np.asarray((R_train != 0).sum(axis=0)).ravel() + 1
    head = pop >= np.quantile(pop, 0.8)
    disc = _dcg_discount(k)

    P, Rc, N, H, NOV, HEAD = [], [], [], [], [], []
    rec_items: set[int] = set()
    for s in range(0, len(users), batch):
        ub = users[s:s + batch]
        recs = topk(model.score(R_train[ub], self_idx=ub), R_train[ub], k, allowed=allowed)
        for u, r in zip(ub, recs, strict=True):
            relevant = rel_sets[u]
            hit = np.fromiter((i in relevant for i in r), dtype=np.float32, count=k)
            idcg = disc[: min(len(relevant), k)].sum()
            P.append(hit.sum() / k)
            Rc.append(hit.sum() / len(relevant))
            N.append(float((hit * disc).sum() / idcg))
            H.append(float(hit.any()))
            NOV.append(float(np.mean(-np.log2(pop[r] / R_train.shape[0]))))
            HEAD.append(float(head[r].mean()))
            rec_items.update(r.tolist())
    return {
        f"ndcg@{k}": float(np.mean(N)), f"precision@{k}": float(np.mean(P)), f"recall@{k}": float(np.mean(Rc)),
        f"hit@{k}": float(np.mean(H)), "coverage": len(rec_items) / n_items, "novelty": float(np.mean(NOV)),
        "head_share": float(np.mean(HEAD)), "n_users": int(len(users)),
        "per_user": pd.Series(N, index=users, name="ndcg"),
    }


def rmse(model, R_train: sp.csr_matrix, test: pd.DataFrame, users: np.ndarray, batch: int = 1000) -> dict:
    t = test[test["user"].isin(users)]
    ub_all = np.sort(t["user"].unique())
    err = []
    for s in range(0, len(ub_all), batch):
        ub = ub_all[s:s + batch]
        pred = model.predict(R_train[ub])
        sub = t[t["user"].isin(ub)]
        pos = np.searchsorted(ub, sub["user"].to_numpy())
        err.append(pred[pos, sub["item"].to_numpy()] - sub["rating"].to_numpy())
    e = np.concatenate(err)
    return {"rmse": float(np.sqrt(np.mean(e ** 2))), "mae": float(np.mean(np.abs(e)))}


def paired_bootstrap(a: pd.Series, b: pd.Series, n: int = 1000, seed: int = 0) -> dict:
    """Ayni kullanicilar uzerinde a - b farkinin ortalamasi ve %95 guven araligi."""
    common = a.index.intersection(b.index)
    d = (a.loc[common] - b.loc[common]).to_numpy()
    rng = np.random.default_rng(seed)
    means = d[rng.integers(0, len(d), size=(n, len(d)))].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return {"diff": float(d.mean()), "ci_low": float(lo), "ci_high": float(hi),
            "significant": bool(lo > 0 or hi < 0), "n_users": int(len(d))}
