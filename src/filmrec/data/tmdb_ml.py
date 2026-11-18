"""V4c - MovieLens filmlerini TMDB ile zenginlestir (ozet, Turkce baslik, ekip, afis, fragman...).

Anahtar yoksa asama hata vermez: bos (ama dogru sutunlu) bir dosya yazar ve durumu raporlar.
Boylece pipeline calismaya devam eder; anahtar eklenince `dvc repro -f tmdb_ml tmdb_new` ile tamamlanir.

Cikti: data/interim/tmdb_ml.parquet, reports/tmdb_ml/stats.json
"""
from __future__ import annotations

import sys

import pandas as pd

from filmrec.config import INTERIM, REPORTS, get_logger, params, tmdb_key, write_json
from filmrec.data.tmdb import FIELDS, TMDB, parse_movie

log = get_logger("tmdb_ml")


def empty() -> pd.DataFrame:
    return pd.DataFrame({c: pd.Series(dtype="object") for c in FIELDS})


def main() -> int:
    out = INTERIM / "tmdb_ml.parquet"
    key = tmdb_key()
    if not key:
        log.warning("TMDB_API_KEY yok: zenginlestirme atlandi (bos dosya yazildi).")
        empty().to_parquet(out, index=False)
        write_json(REPORTS / "tmdb_ml" / "stats.json", {"status": "skipped_no_key"})
        return 0

    cat = pd.read_parquet(INTERIM / "catalog_ml.parquet", columns=["tmdb_id"])
    ids = sorted({int(x) for x in cat["tmdb_id"].dropna()})
    log.info("%d film icin TMDB detaylari", len(ids))
    raw = TMDB(key).movies(ids, workers=params()["tmdb"]["workers"])
    rows = [parse_movie(d) for d in raw.values() if d]
    df = pd.DataFrame(rows, columns=FIELDS) if rows else empty()
    df.to_parquet(out, index=False)

    n = max(len(df), 1)
    write_json(REPORTS / "tmdb_ml" / "stats.json", {
        "status": "ok",
        "requested": len(ids),
        "found": len(df),
        "not_found": len(ids) - len(df),
        "coverage": {
            "overview_en": float(df["overview_en"].notna().sum() / n),
            "overview_tr": float(df["overview_tr"].notna().sum() / n),
            "title_tr": float(df["title_tr"].notna().sum() / n),
            "poster": float(df["poster_path"].notna().sum() / n),
            "trailer": float(df["trailer_key"].notna().sum() / n),
            "director": float((df["directors"].map(len) > 0).sum() / n),
            "providers_tr": float((df["providers_tr"].map(len) > 0).sum() / n),
        },
    })
    log.info("Bitti: %d/%d film bulundu", len(df), len(ids))
    return 0


if __name__ == "__main__":
    sys.exit(main())
