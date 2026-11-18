"""V3 - Filtreleme: guvenilir KNN icin az puanli filmleri ve kullanicilari ayiklar.

Esikler params.yaml > filter. Film ve kullanici esikleri birbirini etkiler (bir film silinince
bazi kullanicilar esigin altina duser), bu yuzden degisim kalmayana kadar tekrarlanir (k-core).

Cikti:
  data/interim/ratings.parquet   user, item, rating, ts   (kullanici, sonra zamana gore sirali)
  data/interim/items_ml.parquet  item, movieId, n_ratings, mean_rating
  data/interim/users.parquet     user, userId
  reports/filter/stats.json      her turda ne kaybettik
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from filmrec.config import INTERIM, RAW_DIR, REPORTS, get_logger, params, write_json
from filmrec.data.schemas import ITEMS_ML, RATINGS, USERS, validate

log = get_logger("filter")


def kcore(r: pd.DataFrame, min_item: int, min_user: int, max_rounds: int = 20) -> tuple[pd.DataFrame, list[dict]]:
    rounds = []
    for k in range(1, max_rounds + 1):
        before = len(r)
        item_n = r.groupby("movieId")["movieId"].transform("size")
        r = r[item_n >= min_item]
        user_n = r.groupby("userId")["userId"].transform("size")
        r = r[user_n >= min_user]
        rounds.append({"round": k, "ratings": len(r), "films": r["movieId"].nunique(), "users": r["userId"].nunique()})
        log.info("tur %d: %s puan, %s film, %s kullanici", k, f"{len(r):,}", f"{rounds[-1]['films']:,}",
                 f"{rounds[-1]['users']:,}")
        if len(r) == before:
            break
    return r, rounds


def main() -> int:
    p, seed = params()["filter"], params()["seed"]
    r = pd.read_csv(RAW_DIR / "ratings.csv",
                    dtype={"userId": "int32", "movieId": "int32", "rating": "float32", "timestamp": "int64"},
                    engine="pyarrow")
    start = {"ratings": len(r), "films": r["movieId"].nunique(), "users": r["userId"].nunique()}

    if p.get("min_rating_year"):
        ts0 = int(pd.Timestamp(f"{p['min_rating_year']}-01-01", tz="UTC").timestamp())
        r = r[r["timestamp"] >= ts0]
        log.info("min_rating_year=%s sonrasi: %s puan", p["min_rating_year"], f"{len(r):,}")
    if p.get("max_users"):
        rng = np.random.default_rng(seed)
        users = r["userId"].unique()
        keep = rng.choice(users, size=min(p["max_users"], len(users)), replace=False)
        r = r[r["userId"].isin(keep)]
        log.info("max_users=%s ornegi: %s puan", p["max_users"], f"{len(r):,}")

    r, rounds = kcore(r, p["min_item_ratings"], p["min_user_ratings"])

    movie_ids = np.sort(r["movieId"].unique())
    user_ids = np.sort(r["userId"].unique())
    out = pd.DataFrame({
        "user": np.searchsorted(user_ids, r["userId"].to_numpy()).astype("int32"),
        "item": np.searchsorted(movie_ids, r["movieId"].to_numpy()).astype("int32"),
        "rating": r["rating"].to_numpy(dtype="float32"),
        "ts": r["timestamp"].to_numpy(dtype="int64"),
    }).sort_values(["user", "ts", "item"], kind="stable").reset_index(drop=True)

    g = out.groupby("item")["rating"]
    items = pd.DataFrame({
        "item": np.arange(len(movie_ids), dtype="int32"),
        "movieId": movie_ids.astype("int32"),
        "n_ratings": g.size().reindex(range(len(movie_ids))).to_numpy(dtype="int64"),
        "mean_rating": g.mean().reindex(range(len(movie_ids))).to_numpy(dtype="float32"),
    })
    users = pd.DataFrame({"user": np.arange(len(user_ids), dtype="int32"), "userId": user_ids.astype("int32")})

    out, items, users = validate(out, RATINGS), validate(items, ITEMS_ML), validate(users, USERS)

    INTERIM.mkdir(parents=True, exist_ok=True)
    out.to_parquet(INTERIM / "ratings.parquet", index=False)
    items.to_parquet(INTERIM / "items_ml.parquet", index=False)
    users.to_parquet(INTERIM / "users.parquet", index=False)

    end = {"ratings": len(out), "films": len(items), "users": len(users)}
    write_json(REPORTS / "filter" / "stats.json", {
        "params": p,
        "before": start,
        "after": end,
        "kept_share": {k: end[k] / start[k] for k in start},
        "rounds": rounds,
        "sparsity_after": 1 - end["ratings"] / (end["films"] * end["users"]),
    })
    log.info("Bitti: %s", end)
    return 0


if __name__ == "__main__":
    sys.exit(main())
