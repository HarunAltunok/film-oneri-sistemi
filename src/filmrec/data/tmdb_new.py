"""V5 - Yeni filmler: TMDB'den 2020-2026 arasi, en az N oy almis filmler (MovieLens'te yok).

Bu filmlerin MovieLens puani ve Tag Genome'u yoktur: sistemde "yeni film soguk baslangici" vitrinidir.
TMDB kesif sonuclari zamanla degistigi icin cekilen liste ve tarih raporlanir (anlik goruntu).
Yillara bolunerek sorgulanir; boylece sayfa sinirina takilmaz.

Cikti: data/interim/tmdb_new.parquet, reports/tmdb_new/stats.json
"""
from __future__ import annotations

import sys
from datetime import date

import pandas as pd

from filmrec.config import INTERIM, REPORTS, get_logger, params, tmdb_key, write_json
from filmrec.data.tmdb import FIELDS, TMDB, parse_movie
from filmrec.data.tmdb_ml import empty

log = get_logger("tmdb_new")


def discover_ids(api: TMDB, start: str, end: str, min_votes: int) -> list[int]:
    ids: list[int] = []
    for year in range(int(start[:4]), int(end[:4]) + 1):
        lo = max(start, f"{year}-01-01")
        hi = min(end, f"{year}-12-31")
        page, total = 1, 1
        while page <= total and page <= 500:
            res = api.get("/discover/movie", **{
                "primary_release_date.gte": lo, "primary_release_date.lte": hi,
                "vote_count.gte": min_votes, "sort_by": "vote_count.desc",
                "include_adult": "false", "page": page,
            }) or {}
            ids += [m["id"] for m in res.get("results", [])]
            total = res.get("total_pages", 0)
            page += 1
        log.info("  %d: toplam %d film", year, len(ids))
    return list(dict.fromkeys(ids))


def main() -> int:
    out = INTERIM / "tmdb_new.parquet"
    key = tmdb_key()
    if not key:
        log.warning("TMDB_API_KEY yok: yeni filmler atlandi (bos dosya yazildi).")
        empty().to_parquet(out, index=False)
        write_json(REPORTS / "tmdb_new" / "stats.json", {"status": "skipped_no_key"})
        return 0

    p = params()["tmdb"]
    api = TMDB(key)
    ids = discover_ids(api, p["new_films_from"], p["new_films_to"], p["min_vote_count"])
    known = set(pd.read_parquet(INTERIM / "catalog_ml.parquet", columns=["tmdb_id"])["tmdb_id"].dropna().astype(int))
    new_ids = [i for i in ids if i not in known]
    log.info("Kesif: %d film, MovieLens'te olmayan: %d", len(ids), len(new_ids))

    raw = api.movies(new_ids, workers=p["workers"])
    rows = [parse_movie(d) for d in raw.values() if d]
    df = pd.DataFrame(rows, columns=FIELDS) if rows else empty()
    df.to_parquet(out, index=False)
    write_json(REPORTS / "tmdb_new" / "stats.json", {
        "status": "ok",
        "snapshot_date": date.today().isoformat(),
        "query": {k: p[k] for k in ("new_films_from", "new_films_to", "min_vote_count")},
        "discovered": len(ids),
        "already_in_movielens": len(ids) - len(new_ids),
        "added": len(df),
        "by_year": df["release_date"].str[:4].value_counts().sort_index().to_dict() if len(df) else {},
    })
    return 0


if __name__ == "__main__":
    sys.exit(main())
