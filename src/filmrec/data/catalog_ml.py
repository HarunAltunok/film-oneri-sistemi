"""V4a - MovieLens film katalogu: basliklari temizler, yili ayirir, TMDB/IMDb numaralarini baglar.

Duzeltmeler:
  "Matrix, The (1999)"                         -> baslik "The Matrix", yil 1999
  "Seven (a.k.a. Se7en) (1995)"                -> baslik "Seven", alternatif "Se7en"
  "City of God (Cidade de Deus) (2002)"        -> baslik "City of God", alternatif "Cidade de Deus"
  "(no genres listed)"                         -> bos tur listesi

Cikti: data/interim/catalog_ml.parquet
"""
from __future__ import annotations

import re
import sys

import pandas as pd

from filmrec.config import INTERIM, RAW_DIR, REPORTS, get_logger, write_json

log = get_logger("catalog_ml")

YEAR_RE = re.compile(r"\s*\((\d{4})(?:[-–]\d{0,4})?\)\s*$")
ALT_RE = re.compile(r"\s*\(([^()]*)\)\s*$")
ARTICLES = ("The", "A", "An", "Les", "La", "Le", "L'", "Il", "Der", "Die", "Das", "El", "Los", "Las", "Det", "Den")
TRAIL_ART_RE = re.compile(r"^(.*), (" + "|".join(re.escape(a) for a in ARTICLES) + r")$")


def move_article(t: str) -> str:
    m = TRAIL_ART_RE.match(t.strip())
    if not m:
        return t.strip()
    body, art = m.groups()
    return f"{art}{'' if art.endswith(chr(39)) else ' '}{body}"


def clean_title(raw: str) -> tuple[str, int | None, str | None]:
    """Ham MovieLens basligini (temiz baslik, yil, alternatif baslik) olarak ayirir."""
    s = raw.strip()
    year = None
    m = YEAR_RE.search(s)
    if m:
        year = int(m.group(1))
        s = s[: m.start()]
    alt = None
    m = ALT_RE.search(s)
    if m and s[: m.start()].strip():
        alt = m.group(1).strip()
        alt = re.sub(r"^a\.k\.a\.\s*", "", alt, flags=re.I)
        s = s[: m.start()]
    return move_article(s), year, (move_article(alt) if alt else None)


def main() -> int:
    items = pd.read_parquet(INTERIM / "items_ml.parquet")
    movies = pd.read_csv(RAW_DIR / "movies.csv")
    links = pd.read_csv(RAW_DIR / "links.csv", dtype={"imdbId": "Int64", "tmdbId": "Int64"})

    df = items.merge(movies, on="movieId", how="left").merge(links, on="movieId", how="left")
    parts = df["title"].map(clean_title)
    df["title_raw"] = df["title"]
    df["title"] = parts.map(lambda x: x[0])
    df["year"] = parts.map(lambda x: x[1]).astype("Int64")
    df["alt_title"] = parts.map(lambda x: x[2])
    df["genres"] = df["genres"].map(lambda g: [] if g == "(no genres listed)" else g.split("|"))
    df["imdb_id"] = df["imdbId"].map(lambda x: None if pd.isna(x) else f"tt{int(x):07d}")
    df = df.rename(columns={"tmdbId": "tmdb_id"}).drop(columns=["imdbId"])

    dup_tmdb = df["tmdb_id"].dropna().duplicated(keep=False)
    report = {
        "films": len(df),
        "missing_year": int(df["year"].isna().sum()),
        "missing_tmdb_id": int(df["tmdb_id"].isna().sum()),
        "duplicate_tmdb_id": int(dup_tmdb.sum()),
        "no_genre": int((df["genres"].map(len) == 0).sum()),
        "with_alt_title": int(df["alt_title"].notna().sum()),
        "article_moved": int((df["title"] != df["title_raw"].map(lambda t: YEAR_RE.sub("", t).strip())).sum()),
        "examples": df.loc[df["title_raw"].str.contains(r", The \(|a\.k\.a\.", regex=True),
                           ["title_raw", "title", "alt_title", "year"]].head(8).to_dict("records"),
    }
    cols = ["item", "movieId", "tmdb_id", "imdb_id", "title", "alt_title", "title_raw", "year", "genres",
            "n_ratings", "mean_rating"]
    df[cols].to_parquet(INTERIM / "catalog_ml.parquet", index=False)
    write_json(REPORTS / "catalog_ml" / "stats.json", report)
    log.info("Katalog: %d film | TMDB numarasi eksik: %d | yinelenen TMDB: %d", len(df), report["missing_tmdb_id"],
             report["duplicate_tmdb_id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
