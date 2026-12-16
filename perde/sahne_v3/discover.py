"""Aynı beşliyi temsil etmeyi sürdürerek son sırada keşif deneyi."""

import numpy as np


def explore(c, r, model, balanced):
    from deneyler.lambdarank import sirala

    x, _ = sirala.matrix(r, True)
    assert (r.ids >= 0).all()
    order = np.argsort(-model.predict(x, num_threads=4).reshape(r.ids.shape), axis=1, kind="stable")
    out = balanced.copy()
    for j, row in enumerate(balanced):
        covers = r.parts[j] > 0
        need = covers[row[-1]] & ~covers[row[:-1]].any(axis=0)
        ids = [i for i in order[j, :20] if i not in row[:-1] and covers[i, need].all()]
        out[j, -1] = min([row[-1], *ids], key=lambda i: c.counts[r.ids[j, i]])
        assert len(set(out[j])) == 10 and (covers[out[j]].any(0) >= covers[row].any(0)).all()
    return out
