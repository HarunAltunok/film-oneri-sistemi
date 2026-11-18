"""V4b - Tag Genome: her film icin 1.128 etikette 0-1 arasi uygunluk puani (yogun matris).

Yalnizca filtreden gecen filmler tutulur. Her film icin en guclu etiketler ayrica cikarilir
(aciklamalar ve web sitesi icin: "atmosferik", "zaman yolculugu" ...).

Cikti:
  data/processed/genome.npz          matrix (n_film_genome x n_tag, float32), item (film indeksleri)
  data/processed/genome_tags.parquet tagId, tag, col
  data/interim/genome_top.parquet    item, top_tags (en guclu 10 etiket)
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from filmrec.config import INTERIM, PROCESSED, RAW_DIR, REPORTS, get_logger, write_json

TOP_N = 10
log = get_logger("genome")


def main() -> int:
    items = pd.read_parquet(INTERIM / "items_ml.parquet", columns=["item", "movieId"])
    tags = pd.read_csv(RAW_DIR / "genome-tags.csv").sort_values("tagId").reset_index(drop=True)
    tags["col"] = np.arange(len(tags), dtype="int32")
    scores = pd.read_csv(RAW_DIR / "genome-scores.csv",
                         dtype={"movieId": "int32", "tagId": "int32", "relevance": "float32"}, engine="pyarrow")

    scores = scores.merge(items, on="movieId", how="inner")
    film_items = np.sort(scores["item"].unique())
    row = np.searchsorted(film_items, scores["item"].to_numpy())
    col = tags.set_index("tagId").loc[scores["tagId"], "col"].to_numpy()
    M = np.zeros((len(film_items), len(tags)), dtype=np.float32)
    M[row, col] = scores["relevance"].to_numpy()

    complete = (M > 0).sum(axis=1)
    if (complete < len(tags) * 0.99).any():
        log.warning("Bazi filmlerde genome eksik hucre var: en az %d/%d", complete.min(), len(tags))

    top_idx = np.argsort(-M, axis=1)[:, :TOP_N]
    tag_names = tags["tag"].to_numpy()
    top = pd.DataFrame({"item": film_items.astype("int32"),
                        "top_tags": [list(tag_names[r]) for r in top_idx]})

    PROCESSED.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(PROCESSED / "genome.npz", matrix=M, item=film_items.astype("int32"))
    tags.to_parquet(PROCESSED / "genome_tags.parquet", index=False)
    top.to_parquet(INTERIM / "genome_top.parquet", index=False)

    write_json(REPORTS / "genome" / "stats.json", {
        "films_with_genome": int(len(film_items)),
        "films_total": int(len(items)),
        "coverage": float(len(film_items) / len(items)),
        "tags": int(len(tags)),
        "matrix_mb": float(M.nbytes / 1e6),
        "examples": top.merge(items, on="item").head(5).assign(top_tags=lambda d: d.top_tags.map(lambda t: t[:5]))
                       .to_dict("records"),
    })
    log.info("Genome: %d/%d film (%.1f%%), %d etiket", len(film_items), len(items),
             100 * len(film_items) / len(items), len(tags))
    return 0


if __name__ == "__main__":
    sys.exit(main())
