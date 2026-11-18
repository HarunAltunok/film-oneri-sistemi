"""V6 - Tek film katalogu: MovieLens + Tag Genome etiketleri + TMDB detaylari + 2020-2026 yeni filmler.

Ortak anahtar tmdb_id. MovieLens filmleri item 0..n-1 numaralarini korur (puanlar bu numaralarla),
yeni filmler onlarin arkasina eklenir. Eksikler TMDB'den doldurulur: yil (cikis tarihinden),
tur (TMDB turleri MovieLens sozlugune cevrilerek).

Cikti: data/processed/films.parquet, reports/merge/stats.json
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from filmrec.config import INTERIM, PROCESSED, REPORTS, get_logger, write_json
from filmrec.data.schemas import FILMS, validate

log = get_logger("merge")

# TMDB tur adi -> MovieLens tur sozlugu (eslesmeyenler oldugu gibi kalir)
GENRE_MAP = {"Science Fiction": "Sci-Fi", "Family": "Children", "Music": "Musical", "TV Movie": "Drama"}
LIST_COLS = ["genres", "genres_tmdb", "countries", "directors", "writers", "cast", "cast_detail", "keywords",
             "providers_tr", "genome_tags"]


def _as_list(x) -> list:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return []
    return list(x)


def map_genres(gs) -> list[str]:
    """TMDB turlerini MovieLens sozlugune cevirir. Eksik deger (NaN/None) bos liste olur."""
    return list(dict.fromkeys(GENRE_MAP.get(g, g) for g in _as_list(gs)))


def main() -> int:
    ml = pd.read_parquet(INTERIM / "catalog_ml.parquet")
    top = pd.read_parquet(INTERIM / "genome_top.parquet").rename(columns={"top_tags": "genome_tags"})
    t_ml = pd.read_parquet(INTERIM / "tmdb_ml.parquet")
    t_new = pd.read_parquet(INTERIM / "tmdb_new.parquet")

    # --- MovieLens filmleri
    df = ml.merge(top, on="item", how="left")
    df["has_genome"] = df["genome_tags"].notna()
    t_ml = t_ml.drop_duplicates("tmdb_id")
    if len(t_ml):
        t_ml["tmdb_id"] = t_ml["tmdb_id"].astype("Int64")
    df = df.merge(t_ml, on="tmdb_id", how="left", suffixes=("", "_tmdb"))
    df["has_tmdb"] = df["title_en"].notna() if "title_en" in df else False
    df["source"] = "movielens"

    tmdb_year = pd.to_numeric(df.get("release_date", pd.Series(dtype=str)).str[:4], errors="coerce").astype("Int64")
    filled_year = int((df["year"].isna() & tmdb_year.notna()).sum())
    df["year"] = df["year"].fillna(tmdb_year)
    no_genre = df["genres"].map(len) == 0
    df.loc[no_genre, "genres"] = df.loc[no_genre, "genres_tmdb"].map(map_genres)
    filled_genre = int((no_genre & (df["genres"].map(len) > 0)).sum())

    # --- 2020-2026 yeni filmler
    n_ml = len(df)
    new = t_new[~t_new["tmdb_id"].isin(df["tmdb_id"].dropna())].drop_duplicates("tmdb_id").copy()
    if len(new):
        new["item"] = np.arange(n_ml, n_ml + len(new), dtype="int32")
        new["source"] = "tmdb_new"
        new["title"] = new["title_en"]
        new["year"] = pd.to_numeric(new["release_date"].str[:4], errors="coerce").astype("Int64")
        new["genres"] = new["genres_tmdb"].map(map_genres)
        new["has_genome"], new["has_tmdb"] = False, True
        new["tmdb_id"] = new["tmdb_id"].astype("Int64")
        new["imdb_id"] = new["imdb_id_tmdb"]
        df = pd.concat([df, new], ignore_index=True)

    df["item"] = df["item"].astype("int32")
    df["movieId"] = df["movieId"].astype("Int32")
    df["tmdb_id"] = df["tmdb_id"].astype("Int64")
    df["ml_n_ratings"] = df.pop("n_ratings").fillna(0).astype("int64")
    df["ml_mean_rating"] = df.pop("mean_rating").astype("float32")
    df["has_genome"] = df["has_genome"].fillna(False).astype(bool)
    df["has_tmdb"] = df["has_tmdb"].fillna(False).astype(bool)
    for c in LIST_COLS:
        if c in df:
            df[c] = df[c].map(_as_list)
    df = df.drop(columns=[c for c in ("title_raw", "imdb_id_tmdb") if c in df]).sort_values("item")

    df = validate(df.reset_index(drop=True), FILMS)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PROCESSED / "films.parquet", index=False)

    ml_part = df[df["source"] == "movielens"]
    write_json(REPORTS / "merge" / "stats.json", {
        "films_total": len(df),
        "films_movielens": len(ml_part),
        "films_new_2020_2026": int((df["source"] == "tmdb_new").sum()),
        "movielens_with_tmdb": int(ml_part["has_tmdb"].sum()),
        "movielens_with_genome": int(ml_part["has_genome"].sum()),
        "year_filled_from_tmdb": filled_year,
        "genre_filled_from_tmdb": filled_genre,
        "still_missing_year": int(df["year"].isna().sum()),
        "still_no_genre": int((df["genres"].map(len) == 0).sum()),
        "columns": list(df.columns),
    })
    log.info("Katalog: %d film (%d MovieLens + %d yeni) | TMDB: %d", len(df), len(ml_part),
             len(df) - len(ml_part), int(df["has_tmdb"].sum()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
