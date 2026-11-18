"""V7 - Zamana dayali bolme + degerlendirme kullanicilari + yeni-film simulasyonu.

Her kullanicinin puanlari zamana gore siralanir:
    [ ---------- fit ---------- | val | ---- test ---- ]
     en eski                                   en yeni
test = en yeni %test_frac, val = kalanin en yeni %val_frac. Model gecmisten ogrenir, gelecegi tahmin eder.
Sizinti kontrolu: her kullanicida fit <= val <= test (zaman damgasi).

Ek olarak:
  eval_users  : degerlendirmede kullanilan rastgele (seed) test kullanicilari (hiz icin)
  cold_items  : yeni-film deneyi icin egitimden tamamen saklanacak filmler (rastgele, seed)

Cikti: data/processed/ratings_{fit,val,test}.parquet, eval_users.parquet, cold_items.parquet
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from filmrec.config import INTERIM, PROCESSED, REPORTS, get_logger, params, write_json
from filmrec.data.schemas import SPLIT, validate

log = get_logger("split")


def temporal_split(r: pd.DataFrame, test_frac: float, val_frac: float) -> pd.Series:
    """Her satir icin 'fit' / 'val' / 'test' etiketi. r kullanici ve zamana gore sirali olmali."""
    n = r.groupby("user")["user"].transform("size").to_numpy()
    pos = r.groupby("user").cumcount().to_numpy()               # 0 = en eski
    n_test = np.maximum(1, np.floor(n * test_frac)).astype(int)
    n_rest = n - n_test
    n_val = np.maximum(1, np.floor(n_rest * val_frac)).astype(int)
    label = np.full(len(r), "fit", dtype=object)
    label[pos >= n_rest - n_val] = "val"
    label[pos >= n_rest] = "test"
    return pd.Series(label, index=r.index)


def main() -> int:
    p, seed = params()["split"], params()["seed"]
    r = pd.read_parquet(INTERIM / "ratings.parquet")
    r = r.sort_values(["user", "ts", "item"], kind="stable").reset_index(drop=True)
    lab = temporal_split(r, p["test_frac"], p["val_frac"])

    parts = {k: validate(r[lab == k].reset_index(drop=True), SPLIT) for k in ("fit", "val", "test")}

    # sizinti kontrolu
    mx_fit = parts["fit"].groupby("user")["ts"].max()
    mn_val, mx_val = parts["val"].groupby("user")["ts"].min(), parts["val"].groupby("user")["ts"].max()
    mn_test = parts["test"].groupby("user")["ts"].min()
    leak_fv = int((mx_fit > mn_val.reindex(mx_fit.index)).sum())
    leak_vt = int((mx_val > mn_test.reindex(mx_val.index)).sum())
    if leak_fv or leak_vt:
        log.error("Zaman sizintisi: fit>val %d kullanici, val>test %d kullanici", leak_fv, leak_vt)
        return 1

    rng = np.random.default_rng(seed)
    test_users = np.sort(parts["test"]["user"].unique())
    eval_users = np.sort(rng.choice(test_users, size=min(p["eval_users"], len(test_users)), replace=False))
    n_items = int(r["item"].max()) + 1
    cold = np.sort(rng.choice(n_items, size=int(p["cold_item_frac"] * n_items), replace=False))

    PROCESSED.mkdir(parents=True, exist_ok=True)
    for k, df in parts.items():
        df.to_parquet(PROCESSED / f"ratings_{k}.parquet", index=False)
    pd.DataFrame({"user": eval_users.astype("int32")}).to_parquet(PROCESSED / "eval_users.parquet", index=False)
    pd.DataFrame({"item": cold.astype("int32")}).to_parquet(PROCESSED / "cold_items.parquet", index=False)

    write_json(REPORTS / "split" / "stats.json", {
        "params": p,
        "sizes": {k: len(v) for k, v in parts.items()},
        "shares": {k: len(v) / len(r) for k, v in parts.items()},
        "users_with_test": len(test_users),
        "eval_users": len(eval_users),
        "cold_items": len(cold),
        "leakage_users": {"fit_after_val": leak_fv, "val_after_test": leak_vt},
        "test_relevant_share_ge4": float((parts["test"]["rating"] >= 4).mean()),
    })
    log.info("fit %s | val %s | test %s | eval kullanici %d | soguk film %d", f"{len(parts['fit']):,}",
             f"{len(parts['val']):,}", f"{len(parts['test']):,}", len(eval_users), len(cold))
    return 0


if __name__ == "__main__":
    sys.exit(main())
