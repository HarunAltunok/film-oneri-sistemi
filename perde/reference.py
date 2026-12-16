"""Python ile aynı sırasız beşli profillerin tarayıcı karşılaştırmasını hazırla."""

import json
import sys
from pathlib import Path

import numpy as np

from deneyler.bes_sirali.bagimsiz import unseen
from deneyler.bes_sirali.motor import local_engine

if __name__ == "__main__":
    base, models, out = map(Path, sys.argv[1:])
    picks, truth, info = unseen()
    with local_engine(base, models) as recommend:
        expected = [recommend(p).tolist() for p in picks]
    labels = np.array([[i in targets for i in row] for row, targets in zip(expected, truth, strict=True)])
    weights = 1 / np.log2(np.arange(2, 12))
    ideal = weights.cumsum()[np.minimum(10, list(map(len, truth))) - 1]
    report = dict(info, hits=int(labels.any(axis=1).sum()), ndcg=float(((labels @ weights) / ideal).mean()))
    print(report)
    (out / "referans.json").write_text(json.dumps(report, indent=2))
    (out / "kontrol.json").write_text(json.dumps([picks.tolist(), expected]))
