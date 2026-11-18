"""M2 - Nihai degerlendirme: train (= fit + val) uzerinde ogren, test uzerinde BIR KEZ olc.

1. Model karsilastirmasi (10.000 test kullanicisi): Populerlik, User-KNN, klasik Item-KNN,
   Icerik-KNN (yalniz Genome), Hibrit-KNN (icerige buzulen). Ilk-10 metrikleri + RMSE.
2. Eslesik bootstrap: farklar anlamli mi?
3. Yeni film deneyi: filmlerin %5'i egitimden tamamen saklanir; modeller bu filmleri bulabiliyor mu?
   (a) tum katalog icinde, (b) yalnizca yeni filmler rafinda siralama.

Cikti: reports/evaluate/{metrics.json, models.csv, *.png}
"""
from __future__ import annotations

import gc
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from filmrec.config import REPORTS, get_logger, params, read_json, write_json  # noqa: E402
from filmrec.models.data_io import load_splits, matrices, setup_mlflow  # noqa: E402
from filmrec.models.knn import ItemKNN, Popularity, UserKNN  # noqa: E402
from filmrec.models.metrics import evaluate_ranking, paired_bootstrap, rmse  # noqa: E402
from filmrec.models.similarity import compute_components  # noqa: E402

OUT = REPORTS / "evaluate"
log = get_logger("evaluate")


def hybrid_params() -> tuple[dict, dict, dict]:
    """(genel en iyi, klasik en iyi, icerik agirlikli (gamma>0) en iyi) ayarlari."""
    best = read_json(REPORTS / "train" / "best_params.json")
    grid = pd.read_csv(REPORTS / "train" / "grid.csv")
    metric = f"ndcg@{params()['model']['k_eval']}"
    h = grid[grid["gamma"] > 0].sort_values(metric).iloc[-1]
    hyb = {"k": int(h["k"]), "shrink": float(h["shrink"]), "gamma": float(h["gamma"]),
           "tau": None if pd.isna(h["tau"]) else float(h["tau"]), "val_ndcg": float(h[metric])}
    return best["best_hybrid"], best["best_cf"], hyb


def build(C, R, T, cf: dict, hyb: dict, p: dict, seed: int, with_user_knn: bool = True) -> dict:
    kw = lambda b: {"k": b["k"], "shrink": b["shrink"], "tau": b["tau"]}  # noqa: E731
    models = {"Populerlik": Popularity().fit(R)}
    if with_user_knn:
        models["User-KNN"] = UserKNN(**p["user_knn"], seed=seed).fit(R)
    models["Item-KNN (klasik)"] = ItemKNN(C, gamma=0.0, **kw(cf)).fit(R, ts=T)
    models["Icerik-KNN (Genome)"] = ItemKNN(C, k=hyb["k"], tau=hyb["tau"], content_only=True).fit(R, ts=T)
    models["Hibrit-KNN"] = ItemKNN(C, gamma=hyb["gamma"], **kw(hyb)).fit(R, ts=T)
    return models


def main() -> int:
    p, seed = params()["model"], params()["seed"]
    K, metric = p["k_eval"], f"ndcg@{p['k_eval']}"
    best, cf, hyb = hybrid_params()
    d = load_splits()
    train = pd.concat([d.fit, d.val], ignore_index=True)
    users = d.eval_users
    OUT.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- 1) model karsilastirmasi
    R, T = matrices(train, d.n_users, d.n_items)
    C = compute_components(R, d.genome, d.genome_items, p["similarity"])
    models = build(C, R, T, cf, hyb, p, seed)
    res, per_user = {}, {}
    for name, m in models.items():
        e = evaluate_ranking(m, R, d.test, users, k=K, rel_threshold=p["rel_threshold"])
        per_user[name] = e.pop("per_user")
        if isinstance(m, ItemKNN) and not m.content_only:
            e.update(rmse(m, R, d.test, users))
        res[name] = e
        log.info("%-22s NDCG@%d=%.4f  kapsama=%.3f", name, K, e[metric], e["coverage"])

    pairs = [("Item-KNN (klasik)", "Populerlik"), ("Item-KNN (klasik)", "User-KNN"),
             ("Hibrit-KNN", "Item-KNN (klasik)"), ("Icerik-KNN (Genome)", "Populerlik")]
    boot = {f"{a} - {b}": paired_bootstrap(per_user[a], per_user[b], n=p["bootstrap"], seed=seed) for a, b in pairs}
    del models, C
    gc.collect()

    # ---------------------------------------------------------------- 2) yeni film deneyi
    cold = d.cold_items
    cold_mask = np.zeros(d.n_items, dtype=bool)
    cold_mask[cold] = True
    tr_c = train[~cold_mask[train["item"].to_numpy()]]
    Rc, Tc = matrices(tr_c, d.n_users, d.n_items)
    Cc = compute_components(Rc, d.genome, d.genome_items, p["similarity"])
    cold_models = build(Cc, Rc, Tc, cf, hyb, p, seed, with_user_knn=False)
    cold_res = {}
    for name, m in cold_models.items():
        a = evaluate_ranking(m, Rc, d.test, users, k=K, rel_threshold=p["rel_threshold"], relevant_items=cold)
        b = evaluate_ranking(m, Rc, d.test, users, k=K, rel_threshold=p["rel_threshold"], relevant_items=cold,
                             allowed=cold_mask)
        cold_res[name] = {f"tum_katalog_recall@{K}": a[f"recall@{K}"], f"tum_katalog_hit@{K}": a[f"hit@{K}"],
                          f"yeni_raf_ndcg@{K}": b[metric], f"yeni_raf_recall@{K}": b[f"recall@{K}"],
                          "n_users": a["n_users"]}
        log.info("[yeni film] %-22s katalog recall=%.4f | raf NDCG=%.4f", name, a[f"recall@{K}"], b[metric])
    del cold_models

    # odunlesim: yeni filmlere ayri gamma -> ana listede gorunurluk vs genel kalite
    sweep = []
    for gcold in p["gamma_cold_sweep"]:
        m = ItemKNN(Cc, k=hyb["k"], shrink=hyb["shrink"], gamma=hyb["gamma"], tau=hyb["tau"],
                    gamma_cold=gcold).fit(Rc, ts=Tc)
        a = evaluate_ranking(m, Rc, d.test, users, k=K, rel_threshold=p["rel_threshold"], relevant_items=cold)
        w = evaluate_ranking(m, Rc, d.test, users, k=K, rel_threshold=p["rel_threshold"])
        sweep.append({"gamma_cold": gcold, f"yeni_film_recall@{K}": a[f"recall@{K}"],
                      f"yeni_film_hit@{K}": a[f"hit@{K}"], f"genel_{metric}": w[metric], "coverage": w["coverage"]})
        log.info("[odunlesim] gamma_cold=%s yeni recall=%.4f genel NDCG=%.4f", gcold, a[f"recall@{K}"], w[metric])
    del Cc
    gc.collect()

    # ---------------------------------------------------------------- 3) kayit
    table = pd.DataFrame(res).T
    table.to_csv(OUT / "models.csv")
    out = {"settings": {"best_overall": best, "classic": cf, "hybrid": hyb, "eval_users": int(len(users)),
                        "cold_items": int(len(cold))},
           "test": res, "bootstrap": boot, "cold_start": cold_res, "gamma_cold_tradeoff": sweep}
    write_json(OUT / "metrics.json", out)

    sw = pd.DataFrame(sweep)
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(sw[f"yeni_film_recall@{K}"], sw[f"genel_{metric}"], "o-", color="#c44e52")
    for _, r in sw.iterrows():
        lbl = "ayni gamma" if pd.isna(r["gamma_cold"]) else f"gamma_yeni={r['gamma_cold']:g}"
        ax.annotate(lbl, (r[f"yeni_film_recall@{K}"], r[f"genel_{metric}"]), xytext=(5, 4),
                    textcoords="offset points", fontsize=8)
    ax.set(title="Yeni filmleri ana listeye sokmanin bedeli", xlabel=f"yeni filmler: recall@{K} (tum katalog)",
           ylabel=f"genel NDCG@{K}")
    fig.tight_layout()
    fig.savefig(OUT / "yeni_film_odunlesimi.png")
    plt.close(fig)

    fig, ax = plt.subplots(1, 2, figsize=(12, 3.8))
    table[metric].sort_values().plot.barh(ax=ax[0], color="#4c72b0")
    ax[0].set(title=f"Test NDCG@{K} ({len(users):,} kullanici)", xlabel=f"NDCG@{K}")
    cr = pd.DataFrame(cold_res).T
    cr[f"yeni_raf_ndcg@{K}"].sort_values().plot.barh(ax=ax[1], color="#dd8452")
    ax[1].set(title="Hic gorulmemis filmler rafinda siralama", xlabel=f"NDCG@{K}")
    fig.tight_layout()
    fig.savefig(OUT / "karsilastirma.png")
    plt.close(fig)

    mlflow = setup_mlflow()
    with mlflow.start_run(run_name="evaluate"):
        mlflow.log_params({"classic": str(cf), "hybrid": str(hyb), "eval_users": len(users)})
        for name, e in res.items():
            tag = name.split(" ")[0].lower().replace("-", "_")
            mlflow.log_metrics({f"test_{tag}_{kk.replace('@', '_at_')}": v for kk, v in e.items()
                                if isinstance(v, float)})
        for name, e in cold_res.items():
            tag = name.split(" ")[0].lower().replace("-", "_")
            mlflow.log_metrics({f"cold_{tag}_{kk.replace('@', '_at_')}": v for kk, v in e.items()
                                if isinstance(v, float)})
        mlflow.log_artifact(str(OUT / "metrics.json"))
        mlflow.log_artifact(str(OUT / "karsilastirma.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
