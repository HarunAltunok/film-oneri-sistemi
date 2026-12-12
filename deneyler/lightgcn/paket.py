"""Yalnız film vektörleri ve toplu ölçümlerden oluşan taşınabilir paket."""
import hashlib
import json
import math
import os

import numpy as np

from .veri import HERE, OUT, SEED

CONFIG = dict(seed=SEED, depth=3, dim=64, batch=131072, epochs=30, patience=6, lr=0.002, l2=1e-4)
EXPECTED = json.loads((HERE / "veri_kimligi.json").read_text(encoding="utf-8"))
NAMES = ("filmler.npz", "rapor.json")


def atomic(path, write):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("wb") as stream:
        write(stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


def best(history):
    return max(history, key=lambda row: (row["hit50"], row["ndcg10"]))


def done(history, config):
    return bool(history) and (len(history) >= config["epochs"]
                              or len(history) - best(history)["epoch"] >= config["patience"])


def export(folder, data, config, history, vectors):
    npz, report = (folder / f for f in NAMES)
    atomic(npz, lambda f: np.savez_compressed(f, vectors=vectors))
    meta = {"data": data, "config": config, "history": history, "best_epoch": best(history)["epoch"],
            "sha256": hashlib.sha256(npz.read_bytes()).hexdigest()}
    atomic(report, lambda f: f.write((json.dumps(meta, indent=2, allow_nan=False) + "\n").encode()))


def verify(folder=OUT, data=None, config=None):
    data = EXPECTED if data is None else data
    config = CONFIG if config is None else config
    npz, report = (folder / f for f in NAMES)
    meta = json.loads(report.read_text(encoding="utf-8"))
    if (set(meta) != {"config", "data", "history", "best_epoch", "sha256"}
            or meta["data"] != data or meta["config"] != config):
        raise ValueError("Paketin veri veya eğitim kimliği uyuşmuyor.")
    if hashlib.sha256(npz.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError("Film vektörlerinin SHA-256 özeti uyuşmuyor.")
    with np.load(npz, allow_pickle=False) as archive:
        if archive.files != ["vectors"]:
            raise ValueError("Paket yalnız film vektörlerini içermeli.")
        x = archive["vectors"]
    if x.shape != (data["movies"], config["dim"]) or x.dtype != np.float32 or not np.isfinite(x).all():
        raise ValueError("Geçersiz film vektörleri.")
    norms = np.linalg.norm(x, axis=1)
    if np.count_nonzero(norms) != data["active_movies"] or not np.allclose(norms[norms > 0], 1, atol=1e-5):
        raise ValueError("Film sayısı veya vektör uzunluğu hatalı.")
    history = meta["history"]
    for epoch, row in enumerate(history, 1):
        if (set(row) != {"epoch", "loss", "ndcg10", "hit10", "hit50", "recall50", "full50"}
                or row["epoch"] != epoch or not math.isfinite(row["loss"]) or row["loss"] < 0
                or not 0 <= row["full50"] <= data["dev_profiles"]
                or not 0 <= row["hit10"] <= row["hit50"] <= 1
                or not 0 <= row["ndcg10"] <= 1.000001 or not 0 <= row["recall50"] <= 1):
            raise ValueError("Geçersiz epoch kaydı.")
    if not done(history, config) or done(history[:-1], config) or best(history)["epoch"] != meta["best_epoch"]:
        raise ValueError("Eğitim tamamlanmamış veya en iyi epoch hatalı.")
    return x, meta
