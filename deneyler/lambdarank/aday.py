"""Adaylar ve yalnızca seçimler, film bilgisi ve eğitim grafından hesaplanan özellikler."""

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.preprocessing import MultiLabelBinarizer

from deneyler.anlamsal import vektor
from deneyler.bes_film import deney as base
from deneyler.coklu_ilgi import olcum as multi
from deneyler.lightgcn import veri
from filmrec.config import PROCESSED

from . import graf

LIMIT = 50


def profiles(users):
    history = pd.concat([multi.read_events(p, users) for p in ("fit", "val")], ignore_index=True)
    picks, targets, _ = base.profiles(history, multi.read_events("test", users))
    eligible = picks.index.intersection(targets.index).sort_values()
    seeds = np.sort(np.stack(picks.loc[eligible]), axis=1)
    truth = targets.loc[eligible].tolist()
    assert all(t.isdisjoint(s) for s, t in zip(seeds, truth, strict=True))
    return seeds, truth


def top(scores, limit=LIMIT):
    # Pozitif skor, sonra küçük film kimliği. -1 yalnızca boş satırı doldurur.
    idx = np.flatnonzero(scores > 0)
    return idx[np.argsort(-scores[idx], kind="stable")[:limit]]


def pools(knn, light, seeds):
    """İki liste aynı seçimler için. Karma havuza 10 farklı ek film girer."""
    n = len(seeds)
    a = np.full((n, LIMIT), -1, np.int32)
    b = np.full_like(a, -1)
    for row, chosen in enumerate(seeds):
        scores = knn[chosen].sum(axis=0)
        scores[chosen] = 0
        ids = top(scores)
        a[row, : len(ids)] = ids
        other = light[row].copy()
        other[chosen] = 0
        other[ids[:40]] = 0
        mixed = np.r_[ids[:40], top(other, 10)]
        mixed = np.r_[mixed, ids[~np.isin(ids, mixed)]][:LIMIT]
        b[row, : len(mixed)] = mixed
    return a, b


def pad_codes(rows):
    table = np.full((len(rows), 3), -1, dtype=np.int32)
    vocab = {}
    for i, row in enumerate(rows):
        for j, name in enumerate(row[:3]):
            table[i, j] = vocab.setdefault(name, len(vocab))
    return table


class Catalog:
    def __init__(self, work):
        meta = json.loads((work / "stats.json").read_text())
        assert meta["group_hash"] == veri.digest(*graf.split(fresh=meta["seed"] == graf.FRESH_SEED))
        self.knn = sparse.load_npz(work / "knn.npz").T.toarray(order="C")
        n = len(self.knn)
        self.light = np.load(work / "light.npy")
        texts, _ = vektor.catalog()
        self.text = vektor.centered(np.load(vektor.cache_path(texts)), texts)
        self.genome = multi.vectors(n)
        with np.load(work / "pop.npz") as f:
            self.counts, self.mean, likes = f["counts"], f["mean"], f["likes"]
        self.like_rate = likes / self.counts.clip(min=1)
        assert np.array_equal(np.linalg.norm(self.light, axis=1) > 0, likes > 0)
        films = pd.read_parquet(
            PROCESSED / "films.parquet", columns=["item", "year", "genres", "directors", "original_language"]
        )
        films = films.set_index("item").loc[np.arange(n)]
        self.directors = pad_codes(films.directors)
        self.year = films.year.to_numpy(dtype=np.float32, na_value=np.nan)
        self.language = pd.factorize(films.original_language)[0]
        self.genres = MultiLabelBinarizer().fit_transform(films.genres).astype(np.float32)
        assert len(self.light) == len(texts) == n == meta["movies"]


def similarity(x, seeds, ids):
    return np.matmul(x[ids], x[seeds].transpose(0, 2, 1))


def features(c, seeds, ids, pop_base, browser=False):
    # Eksik aday satırlarının verileri eğitimden ve ölçümden önce maskelenir.
    ids = ids.clip(min=0)
    parts = c.knn[seeds[:, None, :], ids[:, :, None]]
    score = parts.sum(axis=2)
    values = {
        "knn": score,
        "knn_max": parts.max(axis=2),
        "knn_ikinci": np.sort(parts, axis=2)[:, :, -2],
        "destek": (parts > 0).sum(axis=2),
        "baskin_pay": parts.max(axis=2) / score.clip(min=1e-9),
        "puan_sayisi": c.counts[ids],
        "ortalama": c.mean[ids],
        "begeni_orani": c.like_rate[ids],
        "goreli_populerlik": np.log1p(c.counts[ids]) - pop_base,
        "yil": c.year[ids],
        "en_yeni_fark": c.year[ids] - np.nanmax(c.year[seeds], axis=1, keepdims=True),
    }
    gaps = np.abs(c.year[ids, None] - c.year[seeds[:, None, :]])
    values["yil_min_fark"] = np.nan_to_num(gaps, nan=999).min(axis=2)
    lang = c.language[ids, None]
    values["dil"] = ((lang == c.language[seeds[:, None, :]]) & (lang >= 0)).sum(axis=2)
    director = c.directors[ids, :, None]
    values["yonetmen"] = ((director == c.directors[seeds].reshape(len(seeds), 1, 1, -1)) & (director >= 0)).any(
        axis=(2, 3)
    )
    for key, x in (("tur", c.genres), ("genome", c.genome), ("ozet", c.text), ("gcn", c.light)):
        if browser:
            # JS Number ile çift duyarlıklı birikim, ardından Math.fround.
            sim = np.einsum("bnd,bkd->bnk", x[ids], x[seeds], dtype=np.float64).astype(np.float32)
        else:
            sim = similarity(x, seeds, ids)
        values[key + "_max"] = sim.max(axis=2)
        values[key + "_ort"] = sim.mean(axis=2)
        values[key + "_min"] = sim.min(axis=2)
        values[key + "_knn"] = (sim * parts).sum(axis=2) / score.clip(min=1e-9)
    return list(values), np.stack(list(values.values()), axis=2).astype(np.float32), parts


@dataclass
class Rows:
    names: list
    ids: np.ndarray
    x: np.ndarray
    parts: np.ndarray
    y: np.ndarray
    sizes: np.ndarray


def labels(ids, truth):
    return np.array([[int(i in target) for i in row] for row, target in zip(ids, truth, strict=True)], dtype=np.int8)


def build(c, profiles_data, *, browser=False):
    picks, truth = profiles_data
    output = {}
    n = len(picks)
    for start in range(0, n, 128):
        stop = min(n, start + 128)
        sel = picks[start:stop]
        # Önceki deneydeki tek profil çarpımını koru. Toplu çarpım yakın puanların sırasını değiştirebiliyor.
        scores = np.stack([c.light @ c.light[p].mean(axis=0) for p in sel])
        knn, mixed = pools(c.knn, scores, sel)
        pop_base = np.log1p(c.counts[sel]).mean(axis=1, keepdims=True)
        # Aynı ilk 40 adayı iki kere hesaplama.
        union = np.column_stack([knn, mixed[:, 40:]])
        if np.any(knn[:, 39] < 0):
            union = np.column_stack([knn, mixed])
        names, x, parts = features(c, sel, union, pop_base, browser)
        for name, ids in (("knn", knn), ("karma", mixed)):
            if name not in output:
                output[name] = Rows(
                    names,
                    np.empty((n, LIMIT), np.int32),
                    np.empty((n, LIMIT, len(names)), np.float32),
                    np.empty((n, LIMIT, 5), np.float32),
                    np.empty((n, LIMIT), np.int8),
                    np.array([len(t) for t in truth]),
                )
            batch = output[name]
            idx = np.arange(LIMIT) if name == "knn" else np.r_[0:40, 50:60]
            if union.shape[1] == 100 and name == "karma":
                idx = np.arange(50, 100)
            assert np.array_equal(union[:, idx], ids)
            batch.ids[start:stop] = ids
            batch.x[start:stop] = x[:, idx]
            batch.parts[start:stop] = parts[:, idx]
            batch.y[start:stop] = labels(ids, truth[start:stop])
    return output


def prepare(work):
    _, train, dev, _ = graf.split()
    catalog = Catalog(work)
    for name, users in [("train", train), ("dev", dev)]:
        inputs = profiles(users)
        print(name, len(inputs[0]), flush=True)
        rows = build(catalog, inputs)
        for kind, group in rows.items():
            print(kind, group.x.shape, int(group.y.any(axis=1).sum()), flush=True)
            np.savez(work / f"{name}_{kind}.npz", **vars(group))
        del rows, group


def read(work, part, kind):
    with np.load(work / f"{part}_{kind}.npz", allow_pickle=False) as z:
        return Rows(z["names"].tolist(), z["ids"], z["x"], z["parts"], z["y"], z["sizes"])


if __name__ == "__main__":
    import sys
    from pathlib import Path

    prepare(Path(sys.argv[1]))
