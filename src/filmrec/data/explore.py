"""V2 - Kesif: ham veriyi DEGISTIRMEDEN olcer. Filtre esikleri bu olcumlere bakilarak secilir.

Cikti: reports/explore/stats.json + grafikler (png)
"""
from __future__ import annotations

import sys

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd

from filmrec.config import RAW_DIR, REPORTS, get_logger, write_json

matplotlib.use("Agg")

OUT = REPORTS / "explore"
ITEM_THRESHOLDS = [1, 10, 20, 50, 100, 200, 500]
log = get_logger("explore")


def load_ratings():
    return pd.read_csv(
        RAW_DIR / "ratings.csv",
        dtype={"userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"},
        engine="pyarrow",
    )


def _save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(OUT / name)
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False})

    r = load_ratings()
    movies = pd.read_csv(RAW_DIR / "movies.csv")
    gtags = pd.read_csv(RAW_DIR / "genome-tags.csv")
    gmovies = pd.read_csv(RAW_DIR / "genome-scores.csv", usecols=["movieId"], engine="pyarrow")["movieId"].unique()

    years = pd.to_datetime(r["timestamp"], unit="s").dt.year
    per_item = r.groupby("movieId").size()
    per_user = r.groupby("userId").size()
    has_genome = per_item.index.isin(gmovies)

    thresholds = []
    for t in ITEM_THRESHOLDS:
        keep = per_item >= t
        thresholds.append({
            "min_item_ratings": t,
            "films": int(keep.sum()),
            "ratings_share": float(per_item[keep].sum() / len(r)),
            "genome_share_of_kept": float(has_genome[keep.to_numpy()].mean()) if keep.any() else 0.0,
        })

    stats = {
        "ratings": int(len(r)),
        "users": int(r["userId"].nunique()),
        "films_rated": int(r["movieId"].nunique()),
        "films_in_movies_csv": int(len(movies)),
        "rating_date_min": str(pd.to_datetime(r["timestamp"].min(), unit="s").date()),
        "rating_date_max": str(pd.to_datetime(r["timestamp"].max(), unit="s").date()),
        "sparsity": float(1 - len(r) / (r["userId"].nunique() * r["movieId"].nunique())),
        "rating_mean": float(r["rating"].mean()),
        "rating_share_ge4": float((r["rating"] >= 4).mean()),
        "per_user_quantiles": {q: float(per_user.quantile(q)) for q in (0.0, 0.25, 0.5, 0.75, 0.9, 0.99, 1.0)},
        "per_item_quantiles": {q: float(per_item.quantile(q)) for q in (0.0, 0.25, 0.5, 0.75, 0.9, 0.99, 1.0)},
        "ratings_by_year": {int(k): int(v) for k, v in years.value_counts().sort_index().items()},
        "share_ratings_since": {y: float((years >= y).mean()) for y in (2005, 2010, 2015)},
        "item_thresholds": thresholds,
        "genome_films": int(len(gmovies)),
        "genome_tags": int(len(gtags)),
        "duplicate_ratings": int(r.duplicated(["userId", "movieId"]).sum()),
        "ratings_out_of_range": int((~r["rating"].between(0.5, 5.0)).sum()),
    }
    write_json(OUT / "stats.json", stats)

    # --- grafikler
    fig, ax = plt.subplots(figsize=(9, 3.4))
    s = pd.Series(stats["ratings_by_year"])
    ax.bar(s.index, s.values / 1e6, color="#4c72b0")
    ax.set(title="Yillara gore puan sayisi", xlabel="yil", ylabel="milyon puan")
    _save(fig, "puan_yillara_gore.png")

    # Uzun kuyruk: filmleri aldiklari puan sayisina gore gruplara ayirip her grupta kac film var sayar.
    fig, ax = plt.subplots(figsize=(6, 3.6))
    gruplar = pd.cut(per_item, bins=[0, 9, 49, 99, 999, per_item.max()],
                     labels=["1-9", "10-49", "50-99", "100-999", "1000+"])
    sayim = gruplar.value_counts().sort_index()
    ax.bar(sayim.index.astype(str), sayim.values / 1000, color="#dd8452")
    ax.set(title="Filmler kac puan almis?", xlabel="filmin aldigi puan sayisi", ylabel="film sayisi (bin)")
    _save(fig, "uzun_kuyruk.png")

    fig, ax = plt.subplots(figsize=(5, 3.4))
    r["rating"].value_counts().sort_index().plot.bar(ax=ax, color="#55a868")
    ax.set(title="Puan dagilimi", xlabel="puan", ylabel="adet")
    _save(fig, "puan_dagilimi.png")

    log.info("Yazildi: %s", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
