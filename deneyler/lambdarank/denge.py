"""Finalden sonra tasarlanan ek kontrol. Yalnız geliştirme bölümü kullanılır."""

import json
import sys
from pathlib import Path

import numpy as np

from . import aday, sirala


def complete(order, parts, valid, keep=9):
    """İlk keep konumu koru. Kalan konumlarda daha çok eksik seçime dokunan ilk adayı al."""
    support = (parts > 0) & valid[:, :, None]
    prefix = order[:, :keep]
    selected = np.zeros_like(valid)
    np.put_along_axis(selected, prefix, True, axis=1)
    occupied = np.take_along_axis(support, prefix[:, :, None], axis=1).any(axis=1)
    slots = [prefix]
    for _ in range(10 - keep):
        gain = (support & ~occupied[:, None, :]).sum(axis=2)
        gain[~valid] = -1
        gain[selected] = -2
        best = np.take_along_axis(gain, order, axis=1).argmax(axis=1)
        ids = order[np.arange(len(order)), best]
        slots.append(ids[:, None])
        selected[np.arange(len(order)), ids] = True
        occupied |= support[np.arange(len(order)), ids]
    return np.column_stack(slots)


def main(work):
    import lightgbm as lgb

    rows = aday.read(work, "dev", "knn")
    chosen = json.loads((work / "secim.json").read_text())
    assert chosen["selection"] == "lambda_gcn"
    model = lgb.Booster(model_file=str(work / "lambda_gcn.txt"))
    x, names = sirala.matrix(rows, True)
    assert names == model.feature_name()
    scores = np.full(rows.ids.shape, -np.inf)
    valid = rows.ids >= 0
    scores[valid] = model.predict(x, num_threads=4)
    order = np.argsort(-scores, axis=1, kind="stable")
    out = {}
    for key, plan in {
        "knn_dengeli": sirala.baseline(rows),
        "lambda_gcn": order[:, :10],
        "son_bir": complete(order, rows.parts, valid),
        "son_iki": complete(order, rows.parts, valid, keep=8),
    }.items():
        assert (np.diff(np.sort(plan, axis=1), axis=1) > 0).all()
        out[key], _ = sirala.evaluate(rows, plan)
    report = {"stage": "exploratory_development_only", "profiles": len(rows.ids), "results": out}
    (work / "denge.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(report)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
