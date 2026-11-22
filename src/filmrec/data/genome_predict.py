"""V6b - Genome'u olmayan filmler icin TMDB metninden Tag Genome tahmini.

1. Dogrulama: Genome'lu filmlerin %holdout_frac'i ayrilir; uc yontem (ridge, knn, ensemble) olculur.
2. Uretim: secilen yontem tum Genome'lu filmlerle egitilir, Genome'u olmayan ama TMDB metni olan
   filmler (2020-2026 yeni filmler) icin tahmin uretilir.

Cikti: data/processed/genome_pred.npz (matrix, item), data/interim/genome_pred_top.parquet,
       reports/genome_predict/stats.json
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from filmrec.config import INTERIM, PROCESSED, REPORTS, get_logger, params, write_json
from filmrec.models.genome_text import GenomePredictor, evaluate_prediction, text_features

TOP_N = 10
log = get_logger("genome_predict")


def main() -> int:
    p, seed = params()["genome_predict"], params()["seed"]
    films = pd.read_parquet(PROCESSED / "films.parquet").sort_values("item").reset_index(drop=True)
    assert (films["item"].to_numpy() == np.arange(len(films))).all(), "film numaralari 0..n-1 olmali"
    g = np.load(PROCESSED / "genome.npz")
    G, g_items = g["matrix"], g["item"]
    tags = pd.read_parquet(PROCESSED / "genome_tags.parquet").sort_values("col")["tag"].to_numpy()

    X = text_features(films)
    has_text = films["has_tmdb"].to_numpy()
    train_items = g_items[has_text[g_items]]
    G_train = G[np.searchsorted(g_items, train_items)]
    target = np.where(has_text & ~np.isin(np.arange(len(films)), g_items))[0]
    log.info("Ozellik %s | egitim %d film | tahmin edilecek %d film", X.shape, len(train_items), len(target))

    # --- 1) dogrulama
    rng = np.random.default_rng(seed)
    hold = rng.random(len(train_items)) < p["holdout_frac"]
    kw = {k: p[k] for k in ("ridge_alpha", "pca_components", "knn_k", "knn_power")}
    validation = {}
    for method in ("ridge", "knn", "ensemble"):
        m = GenomePredictor(method=method, seed=seed, **kw).fit(X[train_items[~hold]], G_train[~hold])
        validation[method] = evaluate_prediction(m.predict(X[train_items[hold]]), G_train[hold], G_train[~hold])
        log.info("dogrulama %-8s %s", method, {k: round(v, 3) for k, v in validation[method].items()})
    baseline = evaluate_prediction(np.tile(G_train[~hold].mean(0), (int(hold.sum()), 1)), G_train[hold],
                                   G_train[~hold])

    # --- 2) uretim
    model = GenomePredictor(method=p["method"], seed=seed, **kw).fit(X[train_items], G_train)
    P = model.predict(X[target]) if len(target) else np.zeros((0, G.shape[1]), np.float32)
    top = np.argsort(-P, axis=1)[:, :TOP_N] if len(target) else np.zeros((0, TOP_N), int)

    PROCESSED.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(PROCESSED / "genome_pred.npz", matrix=P.astype(np.float32), item=target.astype("int32"))
    pd.DataFrame({"item": target.astype("int32"), "top_tags": [list(tags[r]) for r in top]}).to_parquet(
        INTERIM / "genome_pred_top.parquet", index=False)

    ex = films.loc[target].assign(_n=films.loc[target, "vote_count"].fillna(0)).sort_values("_n").tail(5)
    write_json(REPORTS / "genome_predict" / "stats.json", {
        "method": p["method"],
        "train_films": int(len(train_items)),
        "predicted_films": int(len(target)),
        "holdout_films": int(hold.sum()),
        "validation": validation,
        "validation_baseline_mean_genome": baseline,
        "examples": [{"title": t, "year": None if pd.isna(y) else int(y),
                      "predicted_tags": list(tags[np.argsort(-P[np.searchsorted(target, i)])[:6]])}
                     for t, y, i in zip(ex["title"], ex["year"], ex["item"], strict=True)],
    })
    log.info("Bitti: %d film icin Genome tahmini", len(target))
    return 0


if __name__ == "__main__":
    sys.exit(main())
