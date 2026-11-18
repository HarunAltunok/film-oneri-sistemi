"""V2 - Kesif: ham veriyi DEGISTIRMEDEN olcer. Filtre esikleri bu olcumlere bakilarak secilir.

Cikti: reports/explore/stats.json + grafikler (png)
"""
from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from filmrec.config import RAW_DIR, REPORTS, get_logger, write_json  # noqa: E402

OUT = REPORTS / "explore"
ITEM_THRESHOLDS = [1, 10, 20, 50, 100, 200, 500]
log = get_logger("explore")


def load_ratings() -> pd.DataFrame:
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
    links = pd.read_csv(RAW_DIR / "links.csv")
    gtags = pd.read_csv(RAW_DIR / "genome-tags.csv")
    gmovies = pd.read_csv(RAW_DIR / "genome-scores.csv", usecols=["movieId"], engine="pyarrow")["movieId"].unique()
    log.info("ratings: %s satir, bellek %.0f MB", f"{len(r):,}", r.memory_usage(deep=True).sum() / 1e6)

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

    release_year = pd.to_numeric(movies["title"].str.extract(r"\((\d{4})\)\s*$")[0], errors="coerce")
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
        "links_missing_tmdb": int(links["tmdbId"].isna().sum()),
        "movies_no_genre": int((movies["genres"] == "(no genres listed)").sum()),
        "movies_no_year": int(release_year.isna().sum()),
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

    fig, ax = plt.subplots(figsize=(6, 3.6))
    cnt = np.sort(per_item.to_numpy())[::-1]
    ax.plot(np.arange(1, len(cnt) + 1) / len(cnt) * 100, np.cumsum(cnt) / cnt.sum() * 100, color="#dd8452")
    ax.set(title="Uzun kuyruk", xlabel="filmlerin %'si (populerden nadire)", ylabel="kumulatif puan %")
    _save(fig, "uzun_kuyruk.png")

    fig, ax1 = plt.subplots(figsize=(6.5, 3.6))
    th = pd.DataFrame(thresholds)
    ax1.plot(th.min_item_ratings, th.films / 1000, "o-", color="#4c72b0", label="kalan film (bin)")
    ax1.set_xscale("log")
    ax1.set(xlabel="film basina en az puan esigi", ylabel="kalan film (bin)")
    ax2 = ax1.twinx()
    ax2.plot(th.min_item_ratings, th.ratings_share * 100, "s--", color="#c44e52", label="kalan puan %")
    ax2.set_ylabel("kalan puan %")
    ax1.set_title("Film esigi secimi: ne kaybediyoruz?")
    _save(fig, "esik_egrisi.png")

    fig, ax = plt.subplots(figsize=(5, 3.4))
    r["rating"].value_counts().sort_index().plot.bar(ax=ax, color="#55a868")
    ax.set(title="Puan dagilimi", xlabel="puan", ylabel="adet")
    _save(fig, "puan_dagilimi.png")

    log.info("Yazildi: %s", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
