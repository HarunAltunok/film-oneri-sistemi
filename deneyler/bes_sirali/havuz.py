"""KNN ve iki sıralı modelden aday üretimi. Hedefler yalnızca etiketlemede kullanılır."""

import argparse
import json
from pathlib import Path

import numpy as np

from deneyler.lambdarank import aday, graf

PARTS = ("train", "dev", "bench", "fresh", "example")
NETWORKS = ("sasrec", "hstu")
K = 50
EXTRA = 20


def inputs(work, part):
    seeds = np.load(work / f"{part}_picks.npy")
    if part == "example":
        return seeds, [set()]
    truth = [set(t) for t in json.loads((work / f"{part}_truth.json").read_text())]
    return seeds, truth


def base_features(c, picks, ids, browser):
    x = np.empty((*ids.shape, 30), np.float32)
    parts = np.empty((*ids.shape, 5), np.float32)
    for j in range(0, len(ids), 96):
        batch = slice(j, j + 96)
        sel = picks[batch]
        ref = np.log1p(c.counts[sel]).mean(axis=1, keepdims=True)
        names, x[batch], parts[batch] = aday.features(c, sel, ids[batch], ref, browser)
    return names, x, parts


def knn(c, work, part):
    seeds, truth = inputs(work, part)
    ids = np.full((len(seeds), K + EXTRA), -1, dtype=np.int32)
    for j, pick in enumerate(seeds):
        scores = c.knn[pick].sum(axis=0)
        scores[pick] = 0
        top = aday.top(scores, K + EXTRA)
        ids[j, : len(top)] = top
    print(part, "min", int((ids >= 0).sum(1).min()), "short", int((ids[:, K - 1] < 0).sum()), flush=True)
    assert (ids[:, 9] >= 0).all(), "10 adaydan az film var."
    names, x, parts = base_features(c, seeds, ids, part != "train")
    np.savez(
        work / f"{part}_base.npz",
        names=names,
        ids=ids,
        x=x,
        parts=parts,
        y=aday.labels(ids, truth),
        sizes=[len(t) for t in truth],
        seeds=seeds,
    )
    print(part, len(seeds), "KNN>=70", int((ids[:, -1] >= 0).sum()), flush=True)


def topk(scores, k):
    # Eşitlikte küçük film kimliği önce gelir. Sınırdaki eşitlikte tam sıralama yap.
    sub = np.argpartition(-scores, k, axis=1)[:, : k + 1]
    values = np.take_along_axis(scores, sub, axis=1)
    order = np.lexsort((sub, -values), axis=1)
    best = np.take_along_axis(sub, order, axis=1)
    sorted_scores = np.take_along_axis(values, order, axis=1)
    for j in np.flatnonzero(sorted_scores[:, k - 1] == sorted_scores[:, k]):
        best[j] = np.argsort(-scores[j], kind="stable")[: k + 1]
    return best[:, :k]


def extend(first, left, right, extra=EXTRA):
    # Çakışan adayları bir kere kullan, her model sırayla henüz alınmamış bir film seçer.
    result = np.empty((len(first), extra), dtype=np.int32)
    for j, (base, a, b) in enumerate(zip(first, left, right, strict=True)):
        seen = set(base)
        pools = (iter(a), iter(b))
        for i in range(extra):
            new = next(v for v in pools[i % 2] if v not in seen)
            result[j, i] = new
            seen.add(new)
    return result


def network_data(work, part, name, picks):
    with np.load(work / f"{part}_{name}.npz") as saved:
        assert np.array_equal(saved["picks"], picks)
        h, items = saved["h"], saved["items"]
    # Top-70 her turda 50 + 19 daha önce seçilen adayı atlamak için yeterli.
    top = np.empty((len(h), K + EXTRA), dtype=np.int32)
    maximum = np.empty((len(h), 1), np.float32)
    for j in range(0, len(h), 256):
        batch = slice(j, j + 256)
        scores = h[batch] @ items.T
        np.put_along_axis(scores, picks[batch], -np.inf, axis=1)
        top[batch] = topk(scores, K + EXTRA)
        maximum[batch] = scores.max(axis=1, keepdims=True)
    return h, items, top, maximum


def network_features(picks, ids, data, *, unit=None, catalog_logits=None):
    h, items, _, maximum = data
    if unit is None:
        unit = items / np.linalg.norm(items, axis=1, keepdims=True).clip(min=1e-12)
    x = np.empty((*ids.shape, 4), np.float32)
    for j in range(0, len(h), 256):
        batch = slice(j, j + 256)
        selected = ids[batch].clip(min=0)
        # Canlı çıkarımda adayın puanı ve maksimum aynı çarpımdan gelmeli.
        # Eski deneylerin toplu dosyaları tüm katalog puanlarını saklamıyor.
        if catalog_logits is None:
            logits = np.einsum("bnd,bd->bn", items[selected], h[batch])
        else:
            logits = np.take_along_axis(catalog_logits[batch], selected, axis=1)
        sim = aday.similarity(unit, picks[batch], selected)
        x[batch] = np.stack([logits, logits - maximum[batch], sim.max(2), sim.mean(2)], axis=2)
    return x


def mix(c, work, part):
    picks, truth = inputs(work, part)
    with np.load(work / f"{part}_base.npz") as z:
        assert np.array_equal(z["seeds"], picks)
        base = z["ids"]
    networks = [network_data(work, part, name, picks) for name in NETWORKS]
    extra = extend(base[:, :K], networks[0][2], networks[1][2])
    ids = np.column_stack([base, extra])
    assert not (ids[:, :, None] == picks[:, None, :]).any()
    mixed = np.column_stack([base[:, :K], extra])
    # Boş konumlara ayrı işaretler ver, yalnızca gerçek filmlerin benzersizliğini sınayalım.
    distinct = np.where(mixed >= 0, mixed, -1 - np.arange(K + EXTRA))
    assert (np.diff(np.sort(distinct, axis=1), axis=1) > 0).all()
    _, x, parts = base_features(c, picks, extra, part != "train")
    features = np.concatenate([network_features(picks, ids, d) for d in networks], axis=2)
    assert np.isfinite(features).all()
    np.savez(
        work / f"{part}_mix.npz",
        extra=extra,
        x=x,
        parts=parts,
        y=aday.labels(extra, truth),
        nn=features,
        top=np.stack([d[2] for d in networks]),
    )
    print(part, len(picks), "karma aday hazır", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("stage", choices=["base", "mix"])
    parser.add_argument("parts", nargs="*", default=list(PARTS))
    args = parser.parse_args()
    assert json.loads((args.model / "stats.json").read_text())["seed"] == graf.FRESH_SEED
    catalog = aday.Catalog(args.model)
    for part in args.parts:
        (knn if args.stage == "base" else mix)(catalog, args.work, part)
