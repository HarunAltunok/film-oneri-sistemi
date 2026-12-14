"""Eğitilmiş SASRec'ten iki kafa ve katalogdan üç boyutlu örnek izdüşümler çıkar."""

import json
import sys
from pathlib import Path

import numpy as np
import torch
from sklearn.decomposition import PCA

from deneyler.anlamsal import vektor
from deneyler.bes_sirali.vektor import load

SEEDS = [13149, 11229, 2614, 4939, 764]


@torch.inference_mode()
def attention():
    net, _ = load("sasrec")
    layer = net.bloklar.layers[0]
    index = torch.tensor([SEEDS, SEEDS[::-1]]) + 1
    h = net.film_emb(index) * net.boyut**0.5 + net.konum_emb.weight[-5:]
    x = layer.norm1(h)
    mask = torch.ones(5, 5, dtype=torch.bool).triu(1)
    _, weights = layer.self_attn(x, x, x, attn_mask=mask, average_attn_weights=False)
    assert torch.allclose(weights.sum(-1), torch.ones_like(weights[..., 0]))
    return weights.numpy().round(5).tolist()


def project(x, ids):
    y = PCA(3, svd_solver="full").fit_transform(x[ids])
    radii = np.linalg.norm(y, axis=1)
    return np.round(y * (2.5 / np.percentile(radii, 99)), 4).tolist()


def run(work):
    texts, _ = vektor.catalog()
    x = vektor.centered(np.load(vektor.cache_path(texts)), texts)
    y = np.load(work / "light.npy")
    valid = np.flatnonzero(np.linalg.norm(x, axis=1) * np.linalg.norm(y, axis=1) > 0)
    focus = [*SEEDS, 280]
    assert np.isin(focus, valid).all()
    sample = np.random.default_rng(463).choice(np.setdiff1d(valid, focus), 2048 - len(focus), replace=False)
    idx = np.r_[focus, sample]
    return dict(ids=focus, attention=attention(), text=project(x, idx), graph=project(y, idx))


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(json.dumps(run(Path(sys.argv[1])), separators=(",", ":")))
