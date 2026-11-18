"""M1 - Ayar secimi: fit uzerinde ogren, val uzerinde olc (test'e dokunulmaz).

Izgara: k x lambda x gamma x tau (params.yaml > model.grid). Her deneme MLflow'a ayri bir alt kosu
olarak kaydedilir. Iki kazanan secilir:
  best_hybrid : tum izgaradaki en iyi NDCG@10
  best_cf     : gamma = 0 (klasik KNN) icindeki en iyi -> adil taban cizgisi

Cikti: reports/train/grid.csv, reports/train/best_params.json, reports/train/izgara.png
"""
from __future__ import annotations

import itertools
import sys
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from filmrec.config import REPORTS, get_logger, params, write_json  # noqa: E402
from filmrec.models.data_io import load_splits, matrices, setup_mlflow  # noqa: E402
from filmrec.models.knn import ItemKNN, Popularity  # noqa: E402
from filmrec.models.metrics import evaluate_ranking  # noqa: E402
from filmrec.models.similarity import compute_components  # noqa: E402

OUT = REPORTS / "train"
log = get_logger("train")


def main() -> int:
    p, seed = params()["model"], params()["seed"]
    d = load_splits()
    R, T = matrices(d.fit, d.n_users, d.n_items)
    rng = np.random.default_rng(seed)
    users = np.sort(rng.choice(d.eval_users, size=min(p["tune_users"], len(d.eval_users)), replace=False))
    C = compute_components(R, d.genome, d.genome_items, p["similarity"])

    mlflow = setup_mlflow()
    rows = []
    with mlflow.start_run(run_name="tune") as parent:
        mlflow.log_params({"similarity": p["similarity"], "tune_users": len(users), "split": "fit->val",
                           "genome_scale": round(C.scale, 4)})
        pop = evaluate_ranking(Popularity().fit(R), R, d.val, users, k=p["k_eval"], rel_threshold=p["rel_threshold"])
        mlflow.log_metric("val_ndcg_popularity", pop[f"ndcg@{p['k_eval']}"])

        g = p["grid"]
        for k, shrink, gamma in itertools.product(g["k"], g["shrink"], g["gamma"]):
            t0 = time.time()
            m = ItemKNN(C, k=k, shrink=shrink, gamma=gamma).fit(R, ts=T)
            for tau in g["tau"]:
                m.tau = tau
                e = evaluate_ranking(m, R, d.val, users, k=p["k_eval"], rel_threshold=p["rel_threshold"])
                e.pop("per_user")
                row = {"k": k, "shrink": shrink, "gamma": gamma, "tau": tau, **e}
                rows.append(row)
                with mlflow.start_run(run_name=f"k{k}_l{shrink}_g{gamma}_t{tau}", nested=True):
                    mlflow.log_params({"k": k, "shrink": shrink, "gamma": gamma, "tau": tau})
                    mlflow.log_metrics({f"val_{kk.replace('@', '_at_')}": v for kk, v in e.items()})
            log.info("k=%d lambda=%s gamma=%s -> NDCG %s (%.0fs)", k, shrink, gamma,
                     [round(r[f"ndcg@{p['k_eval']}"], 4) for r in rows[-len(g["tau"]):]], time.time() - t0)

        grid = pd.DataFrame(rows)
        metric = f"ndcg@{p['k_eval']}"
        best = grid.loc[grid[metric].idxmax()].to_dict()
        best_cf = grid[grid["gamma"] == 0].pipe(lambda x: x.loc[x[metric].idxmax()]).to_dict()
        clean = lambda r: {"k": int(r["k"]), "shrink": float(r["shrink"]), "gamma": float(r["gamma"]),  # noqa: E731
                           "tau": None if pd.isna(r["tau"]) else float(r["tau"]), "val_ndcg": float(r[metric])}
        result = {"best_hybrid": clean(best), "best_cf": clean(best_cf),
                  "val_ndcg_popularity": pop[metric], "genome_scale": C.scale, "tune_users": len(users)}
        mlflow.log_metrics({"best_val_ndcg": best[metric], "best_cf_val_ndcg": best_cf[metric]})
        mlflow.set_tag("best_params", str(result["best_hybrid"]))
        result["mlflow_run_id"] = parent.info.run_id

    OUT.mkdir(parents=True, exist_ok=True)
    grid.to_csv(OUT / "grid.csv", index=False)
    write_json(OUT / "best_params.json", result)

    # gamma etkisi: en iyi k ve tau'da lambda'ya gore
    sub = grid[(grid["k"] == best["k"]) & (grid["tau"].fillna(-1) == (best["tau"] if pd.notna(best["tau"]) else -1))]
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    for lam, s in sub.groupby("shrink"):
        ax.plot(s["gamma"], s[metric], "o-", label=f"lambda={lam:g}")
    ax.axhline(pop[metric], ls="--", c="gray", label="Populerlik")
    ax.set(title=f"Icerige buzulme (gamma) etkisi | k={int(best['k'])}", xlabel="gamma", ylabel="NDCG@10 (val)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "izgara.png")
    plt.close(fig)
    log.info("En iyi: %s | klasik: %s", result["best_hybrid"], result["best_cf"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
