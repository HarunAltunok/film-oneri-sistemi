"""M3 - Uretim modeli ve web sitesi paketi.

Degerlendirmeden farkli olarak TUM puanlarla (fit + val + test) egitilir: kullaniciya giden model
eldeki butun bilgiyi kullanmalidir. Ayarlar train asamasinin sectigi hibrit ayarlardir (gamma > 0);
boylece hic puani olmayan filmler de icerik uzerinden onerilebilir.

Paket (models/), web sitesi 25 milyon puana ihtiyac duymadan calisir:
  neighbors.parquet  item, neighbor, rank, sim, sim_cf, sim_content, n_common, w_behavior
  items.parquet      gorunum alanlari (baslik, yil, tur, etiketler, TMDB) + item_mean, n_ratings, pop_rank
  model_card.json    ayarlar, veri ozeti, test sonuclari, olusturma zamani
"""
from __future__ import annotations

import sys
from datetime import UTC, datetime

import numpy as np
import pandas as pd

from filmrec.config import MODELS, PROCESSED, REPORTS, get_logger, params, read_json, write_json
from filmrec.evaluate import hybrid_params
from filmrec.models.data_io import load_splits, matrices
from filmrec.models.knn import ItemKNN
from filmrec.models.similarity import compute_components

log = get_logger("export")

ITEM_COLS = ["item", "movieId", "tmdb_id", "imdb_id", "title", "title_tr", "alt_title", "year", "genres",
             "genome_tags", "overview_tr", "overview_en", "tagline_tr", "directors", "cast", "runtime",
             "poster_path", "backdrop_path", "trailer_key", "certification_tr", "providers_tr", "source",
             "has_genome", "has_tmdb"]


def main() -> int:
    p = params()["model"]
    n_keep = p["export_neighbors"]
    _, cf, hyb = hybrid_params()
    d = load_splits()
    allr = pd.concat([d.fit, d.val, d.test], ignore_index=True)
    R, T = matrices(allr, d.n_users, d.n_items)
    C = compute_components(R, d.genome, d.genome_items, p["similarity"])
    m = ItemKNN(C, k=max(hyb["k"], n_keep), shrink=hyb["shrink"], gamma=hyb["gamma"], tau=hyb["tau"]).fit(R, ts=T)

    S = m.S_.tocsr()
    rows = []
    for i in range(S.shape[0]):
        lo, hi = S.indptr[i], S.indptr[i + 1]
        if hi == lo:
            continue
        j, v = S.indices[lo:hi], S.data[lo:hi]
        order = np.argsort(-v)[:n_keep]
        j, v = j[order], v[order]
        n = C.N[i, j]
        rows.append(pd.DataFrame({
            "item": np.int32(i), "neighbor": j.astype("int32"), "rank": np.arange(1, len(j) + 1, dtype="int16"),
            "sim": v.astype("float32"), "sim_cf": C.S_cf[i, j].astype("float32"),
            "sim_content": (C.S_g[i, j] if C.S_g is not None else np.zeros(len(j))).astype("float32"),
            "n_common": n.astype("int32"),
            "w_behavior": (n / (n + hyb["shrink"]) if hyb["shrink"] > 0 else (n > 0)).astype("float32"),
        }))
    nb = pd.concat(rows, ignore_index=True)

    films = pd.read_parquet(PROCESSED / "films.parquet")
    items = films[[c for c in ITEM_COLS if c in films.columns]].copy()
    counts = np.asarray((R != 0).sum(axis=0)).ravel()
    known = items["item"] < d.n_items
    items["n_ratings"] = 0
    items.loc[known, "n_ratings"] = counts[items.loc[known, "item"]]
    items["item_mean"] = np.nan
    items.loc[known, "item_mean"] = m.item_mean_[items.loc[known, "item"]]
    items["pop_rank"] = items["n_ratings"].rank(ascending=False, method="first").astype("int32")

    MODELS.mkdir(parents=True, exist_ok=True)
    nb.to_parquet(MODELS / "neighbors.parquet", index=False)
    items.to_parquet(MODELS / "items.parquet", index=False)
    ev = read_json(REPORTS / "evaluate" / "metrics.json")
    card = {
        "model": "Hibrit-KNN (icerige buzulen item-KNN)",
        "formula": "s_ij = w*S_cf + (1-w)*gamma*S_genome,  w = n_ij/(n_ij+lambda);  skor(u,i) = sum_j s_ij*(r_uj-mu_u)",
        "params": {**hyb, "similarity": p["similarity"], "neighbors_kept": n_keep, "genome_scale": C.scale},
        "global_mean": float(R.data.mean()),
        "user_mean_shrink": 5.0,
        "trained_on": {"ratings": int(R.nnz), "users": int(d.n_users), "films": int(d.n_items),
                       "ratings_until": str(pd.to_datetime(allr["ts"].max(), unit="s").date())},
        "test_metrics": ev["test"].get("Hibrit-KNN"),
        "test_metrics_classic": ev["test"].get("Item-KNN (klasik)"),
        "cold_start": ev["cold_start"].get("Hibrit-KNN"),
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "data_license": "MovieLens 25M (GroupLens, arastirma/egitim; yeniden dagitim yok). "
                        "Harper & Konstan 2015, ACM TiiS 5(4).",
    }
    write_json(MODELS / "model_card.json", card)
    log.info("Paket: %d komsuluk satiri, %d film -> %s", len(nb), len(items), MODELS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
