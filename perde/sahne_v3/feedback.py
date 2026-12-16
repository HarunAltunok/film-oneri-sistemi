"""Birinci önerinin yeniden seçildiği varsayımsal döngü. Girdi sırası başlangıçta rastgele."""

import json
import os
from pathlib import Path
import numpy as np
from deneyler.bes_sirali import bagimsiz, motor
from deneyler.lambdarank import aday

D = Path(os.environ["D"]) / "work"
base = D / "soniki"
p, _, _ = bagimsiz.unseen(1)
c = aday.Catalog(base)
hot = np.argsort(-c.counts, kind="stable")[:132]
g = c.genome
del c
rng = np.random.default_rng(4376)
pick = np.stack([rng.permutation(r) for r in p])
log = []
with motor.local_engine(base, Path("perde/model")) as recommend:
    for i in range(11):
        lists = np.stack([recommend(r) for r in pick])
        vec = g[lists]
        sim = vec @ vec.transpose(0, 2, 1)
        a, b = np.triu_indices(10, k=1)
        log.append(
            dict(
                step=i,
                pop=float(np.isin(lists, hot).mean()),
                div=float(1 - sim[:, a, b].mean()),
                unique=int(np.unique(lists).size),
            )
        )
        print(log[-1], flush=True)
        pick = np.column_stack((pick[:, 1:], lists[:, 0]))
(Path(os.environ["W"]) / "analysis/feedback.json").write_text(json.dumps(log))
