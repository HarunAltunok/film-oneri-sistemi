"""Saklanan modeli beş yerel film kimliğiyle dene. Değerlendirme puanlarını okumaz."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from filmrec.config import PROCESSED

from . import aday, sirala

EXAMPLE = (8523, 9077, 9790, 9951, 11239)


def recommend(work, items):
    import lightgbm as lgb

    c = aday.Catalog(work)
    if len(set(items)) != 5 or len(items) != 5 or min(items) < 0 or max(items) >= len(c.knn):
        raise ValueError("MovieLens bölümünden beş farklı geçerli film kimliği gerekli.")
    seeds = np.sort(np.asarray([items], dtype=np.int32), axis=1)
    report = json.loads((work / "secim.json").read_text())
    name = report["selection"]
    kind, use_light = sirala.VARIANTS[name]
    model = lgb.Booster(model_file=str(work / f"{name}.txt"))
    sim = np.stack([c.light @ c.light[p].mean(axis=0) for p in seeds])
    knn, mixed = aday.pools(c.knn, sim, seeds)
    ids = knn if kind == "knn" else mixed
    pop_base = np.log1p(c.counts[seeds]).mean(axis=1, keepdims=True)
    names, x, _ = aday.features(c, seeds, ids, pop_base)
    active = ids[0] >= 0
    columns = [i for i, col in enumerate(names) if use_light or not col.startswith("gcn_")]
    assert [names[i] for i in columns] == model.feature_name()
    if not active.any():
        raise ValueError("Yeterli komşu bulunamadı.")
    scores = model.predict(x[0, active][:, columns], num_threads=1)
    top = ids[0, active][np.argsort(-scores, kind="stable")[:10]]
    first = knn[0, knn[0] >= 0]
    parts = c.knn[seeds[0]][:, first].T
    sums = parts.sum(axis=1)
    ref = first[sirala.multi.rerank(sums, parts / sums[:, None], 0.65)]
    films = pd.read_parquet(
        PROCESSED / "films.parquet", columns=["item", "title_tr", "title_en", "title", "year"]
    ).set_index("item")
    labels = films.title_tr.fillna(films.title_en).fillna(films.title)

    def titles(idx):
        return [f"{labels.at[i]} ({films.year.at[i]})" for i in idx]

    return {"selections": titles(seeds[0]), "knn": titles(ref), "lambda": titles(top), "recommended_ids": top.tolist()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("films", nargs="*", type=int, default=EXAMPLE)
    options = parser.parse_args()
    print(json.dumps(recommend(options.work, options.films), ensure_ascii=False, indent=2))
