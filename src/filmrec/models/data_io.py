"""Model asamalari icin ortak veri yukleme: bolmeler, seyrek matrisler, Genome, MLflow ayari."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import scipy.sparse as sp

from filmrec.config import INTERIM, PROCESSED, ROOT


@dataclass
class Splits:
    n_users: int
    n_items: int
    fit: pd.DataFrame
    val: pd.DataFrame
    test: pd.DataFrame
    eval_users: np.ndarray
    cold_items: np.ndarray
    genome: np.ndarray
    genome_items: np.ndarray


def load_splits() -> Splits:
    g = np.load(PROCESSED / "genome.npz")
    return Splits(
        n_users=len(pd.read_parquet(INTERIM / "users.parquet", columns=["user"])),
        n_items=len(pd.read_parquet(INTERIM / "items_ml.parquet", columns=["item"])),
        fit=pd.read_parquet(PROCESSED / "ratings_fit.parquet"),
        val=pd.read_parquet(PROCESSED / "ratings_val.parquet"),
        test=pd.read_parquet(PROCESSED / "ratings_test.parquet"),
        eval_users=pd.read_parquet(PROCESSED / "eval_users.parquet")["user"].to_numpy(),
        cold_items=pd.read_parquet(PROCESSED / "cold_items.parquet")["item"].to_numpy(),
        genome=g["matrix"],
        genome_items=g["item"],
    )


def matrices(df: pd.DataFrame, n_users: int, n_items: int) -> tuple[sp.csr_matrix, sp.csr_matrix]:
    """(puan, zaman damgasi) seyrek matrisleri; ikisi ayni seyreklik yapisinda."""
    u, i = df["user"].to_numpy(), df["item"].to_numpy()
    R = sp.csr_matrix((df["rating"].to_numpy(np.float32), (u, i)), shape=(n_users, n_items))
    T = sp.csr_matrix((df["ts"].to_numpy(np.float64), (u, i)), shape=(n_users, n_items))
    R.sort_indices()
    T.sort_indices()
    return R, T


def setup_mlflow(experiment: str = "filmrec-knn"):
    """Yerel MLflow (sqlite). Arayuz:  mlflow ui --backend-store-uri sqlite:///mlflow.db"""
    import mlflow

    mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
    mlflow.set_experiment(experiment)
    return mlflow
