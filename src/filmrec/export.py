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

from filmrec.config import INTERIM, MODELS, PROCESSED, REPORTS, get_logger, params, read_json, write_json
from filmrec.evaluate import hybrid_params
from filmrec.models.data_io import load_splits, matrices
from filmrec.models.knn import ItemKNN
from filmrec.models.similarity import compute_components

log = get_logger("export")

# title: MovieLens adi | title_en: TMDB'deki guncel Ingilizce ad (752 filmde farkli; or. MovieLens'te Endgame
# "Avengers: Infinity War - Part II" diye kayitli) | title_tr: Turkce ad (TMDB'de ayrica girilmisse)
ITEM_COLS = ["item", "movieId", "tmdb_id", "imdb_id", "title", "title_en", "title_tr", "alt_title", "year", "genres",
             "genome_tags", "overview_tr", "overview_en", "tagline_tr", "directors", "cast", "runtime",
             "poster_path", "backdrop_path", "trailer_key", "certification_tr", "providers_tr", "source",
             "has_genome", "has_tmdb", "vote_count", "vote_average"]


def main() -> int:
    p = params()["model"]
    n_keep = p["export_neighbors"]
    _, cf, hyb = hybrid_params()
    d = load_splits()
    films = pd.read_parquet(PROCESSED / "films.parquet").sort_values("item").reset_index(drop=True)
    n_total = len(films)                         # MovieLens filmleri + 2020-2026 yeni filmler
    allr = pd.concat([d.fit, d.val, d.test], ignore_index=True)
    R, T = matrices(allr, d.n_users, n_total)    # yeni filmlerin sutunu bos (puan yok)

    # icerik: gercek Genome + Genome'u olmayan filmler icin TMDB metninden tahmin (genome_predict)
    gp = np.load(PROCESSED / "genome_pred.npz")
    G_all = np.vstack([d.genome, gp["matrix"]])
    g_items = np.concatenate([d.genome_items, gp["item"]])
    C = compute_components(R, G_all, g_items)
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

    items = films[[c for c in ITEM_COLS if c in films.columns]].copy()
    counts = np.asarray((R != 0).sum(axis=0)).ravel()
    items["n_ratings"] = counts[items["item"]].astype("int64")
    items["item_mean"] = films["ml_mean_rating"].to_numpy()   # filmin ortalama puani (filter.py); yeni filmde bos
    # populerlik sirasi: once MovieLens puan sayisi, puansiz (yeni) filmler TMDB oy sayisina gore arkada
    tmdb_votes = films["vote_count"].fillna(0).to_numpy() if "vote_count" in films else np.zeros(n_total)
    items["pop_rank"] = pd.Series(list(zip(-items["n_ratings"], -tmdb_votes, strict=True))).rank(
        method="first").astype("int32").to_numpy()
    pred_top = pd.read_parquet(INTERIM / "genome_pred_top.parquet").set_index("item")["top_tags"]
    items["genome_predicted"] = items["item"].isin(pred_top.index)
    items.loc[items["genome_predicted"], "genome_tags"] = items.loc[items["genome_predicted"], "item"].map(pred_top)

    MODELS.mkdir(parents=True, exist_ok=True)
    nb.to_parquet(MODELS / "neighbors.parquet", index=False)
    items.to_parquet(MODELS / "items.parquet", index=False)
    ev = read_json(REPORTS / "evaluate" / "metrics.json")
    card = {
        "model": "Hibrit-KNN (icerige buzulen item-KNN)",
        "formula": "s_ij = w*S_cf + (1-w)*gamma*S_genome,  w = n_ij/(n_ij+lambda);  skor(u,i) = sum_j s_ij*(r_uj-mu_u)",
        "params": {**hyb, "similarity": "adjusted", "neighbors_kept": n_keep, "genome_scale": C.scale},
        "global_mean": float(R.data.mean()),
        "new_shelf_pop_weight": float(p["new_shelf_pop_weight"]),
        "user_mean_shrink": 5.0,
        "trained_on": {"ratings": int(R.nnz), "users": int(d.n_users), "films_rated": int(d.n_items),
                       "films_total": int(n_total), "films_predicted_genome": int(len(gp["item"])),
                       "ratings_until": str(pd.to_datetime(allr["ts"].max(), unit="s").date())},
        "cold_start_predicted_genome": ev["cold_start"].get("Hibrit-KNN (tahmini Genome)"),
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
