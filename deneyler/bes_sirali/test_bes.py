import sys

import numpy as np
import pytest
from filmrec.config import ROOT

sys.path.insert(0, str(ROOT))
from deneyler.bes_sirali import havuz, profil  # noqa: E402


def test_stable_pool_boundary():
    scores = np.array([[1.0, 2, 3, 1, 1], [3, 4, 4, 5, -np.inf]])
    np.testing.assert_array_equal(havuz.topk(scores, 3), [[2, 1, 0], [3, 1, 2]])


def test_neural_extensions_are_unique_and_skip_first_pool():
    first = np.array([[1, 2, -1]])
    a = np.array([[1, 3, 4, 5, 6, 7]])
    b = np.array([[2, 3, 5, 6, 7, 4]])
    np.testing.assert_array_equal(havuz.extend(first, a, b, 4), [[3, 5, 4, 6]])


def test_only_later_targets(monkeypatch):
    import pandas as pd

    events = {
        "fit": [(v, 4, 1) for v in range(5)],
        "val": [(5, 3, 2), (6, 5, 3)],
        "test": [(7, 4, 3), (8, 5, 4), (9, 3, 5)],
    }

    def read(part, users):
        return pd.DataFrame([(0, *e) for e in events[part]], columns=["user", "item", "rating", "ts"])

    monkeypatch.setattr(profil.multi, "read_events", read)
    picks, truth, count, _ = profil.profiles(np.array([0]))
    np.testing.assert_array_equal(picks, [[1, 2, 3, 4, 6]])
    assert truth == [{8}] and count.tolist() == [1]


def test_checkpoints_and_order():
    import torch
    from deneyler.bes_sirali import vektor

    inputs = torch.tensor([[3, 75, 821, 1274, 1370]])
    assert len(set(map(tuple, vektor.PERM.tolist()))) == 120
    with torch.inference_mode():
        for name in havuz.NETWORKS:
            model, _ = vektor.load(name)
            assert vektor.verify(model, inputs) < 2e-5
            with pytest.raises(ValueError):
                vektor.encode(model, torch.zeros((1, 5), dtype=torch.long))


def test_default_uses_sasrec_for_all_twenty_additions():
    from deneyler.bes_sirali import motor

    assert motor.FINAL == "only_sasrec"
    assert motor.NETWORK_COUNT[motor.FINAL] == 1
    first = np.arange(50)[None, :]
    top = np.arange(70)[None, ::-1]
    extra = havuz.extend(first, top, top)
    np.testing.assert_array_equal(extra, np.arange(69, 49, -1)[None, :])


def test_live_gap_uses_the_catalog_maximum():
    # Seçilen adayların yeniden çarpımı farklı yuvarlansa bile birincinin farkı tam sıfır olmalı.
    picks = np.arange(5)[None, :]
    ids = np.array([[5, 6]])
    items = np.ones((7, 3), dtype=np.float32)
    scores = np.array([[-np.inf] * 5 + [3.0000002, 2.0]], dtype=np.float32)
    data = np.ones((1, 3), dtype=np.float32), items, ids, scores.max(axis=1, keepdims=True)
    features = havuz.network_features(picks, ids, data, catalog_logits=scores)
    assert features[0, 0, 1] == 0
    np.testing.assert_array_equal(features[0, :, 0], scores[0, 5:])
    assert features[0, 1, 1] < 0


def test_bootstrap_keeps_repeated_draws_together():
    import pandas as pd
    from deneyler.bes_sirali.bagimsiz import summarize

    columns = ("hit@10", "recall@10", "ndcg@10")
    scores = pd.DataFrame({k: [1, 0, 0, 1] for k in columns})
    frames = dict(only_sasrec=scores, perde=scores * 0, mix70=scores, sasrec=scores, hstu=scores)
    result = summarize(frames, dict(eligible=2, repeats=2))
    delta = result["comparisons"]["only_sasrec_minus_perde"]["hit@10"]
    assert delta["n_users"] == 2 and delta["ci_low"] == delta["ci_high"] == 0.5
