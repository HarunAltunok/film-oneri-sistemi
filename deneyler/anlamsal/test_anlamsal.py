import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix

from deneyler.anlamsal import anlamsal as exp
from deneyler.anlamsal import vektor


def test_fourth_cohort_is_new_and_reproducible():
    dev = np.arange(10)
    second = np.random.default_rng(42).choice(np.arange(10, 100), 10, replace=False)
    third = exp.multi.cohorts(100, dev)
    fourth = exp.cohort(100, dev)
    assert len(set(fourth)) == 10
    assert not set(fourth).intersection(np.r_[dev, second, third])
    np.testing.assert_array_equal(fourth, exp.cohort(100, dev))


def test_pool_ignores_padding():
    states = np.array([[[3, 0], [0, 4], [100, 100]]], dtype=np.float32)
    np.testing.assert_allclose(vektor.pool(states, np.array([[1, 1, 0]])), [[0.6, 0.8]])


def test_centering_excludes_missing_and_checks_alignment():
    raw = np.eye(3, 384, dtype=np.float32)
    raw[1] = 0
    x = vektor.centered(raw, ["a", "", "b"])
    assert not x[1].any()
    np.testing.assert_allclose(x[0], -x[2])
    with pytest.raises(ValueError):
        vektor.centered(raw, ["a", "b", ""])
    assert vektor.cache_path(["a", "b"]) != vektor.cache_path(["b", "a"])


def test_affinity_is_nonnegative_and_matches_for_sparse_inputs():
    x = np.array([[1, 0], [0, 1], [0, 0], [-1, 0], [0.6, 0.8]])
    for matrix in (x, csr_matrix(x)):
        np.testing.assert_allclose(exp.affinity(matrix, [2, 3, 4], [0, 1]), [0, 0, 0.8])


def test_zero_weight_and_missing_text_reproduce_baseline():
    rng = np.random.default_rng(42)
    values = rng.random((20, 5), dtype=np.float32)
    values = values[np.argsort(-values.sum(axis=1))]
    features = {"missing": np.zeros((25, 2)), "model": rng.random((25, 2))}
    plans = exp.rankings(np.arange(5, 25), values, np.arange(5), features,
                         {"empty": ("missing", 3), "zero": ("model", 0)})
    baseline = exp.multi.rankings(values, np.eye(5), {"tekil": 0.65})["tekil"]
    for name in ("tekil", "zero", "empty"):
        np.testing.assert_array_equal(plans[name], baseline)


def test_reordering_preserves_first_item_and_never_duplicates():
    values = np.ones((20, 5))
    x = np.zeros((25, 1))
    x[[0, 24]] = 1
    plans = exp.rankings(np.arange(5, 25), values, np.arange(5), {"x": x}, {"bonus": ("x", 1)})
    assert plans["bonus"][:2].tolist() == [0, 19]
    assert len(set(plans["bonus"])) == 10


def test_empty_pool_and_short_lists():
    for n in (0, 1, 8):
        plans = exp.rankings(np.arange(5, 5 + n), np.ones((n, 5)), np.arange(5),
                             {"s": csr_matrix((13, 2))}, {"bonus": ("s", 0.3)})
        assert set(plans["bonus"]) == set(range(n))


def test_choose_uses_only_own_ndcg_and_breaks_ties_by_grid_order():
    grid = {"a": ("x", 0.1), "b": ("x", 0.3), "c": ("y", 3)}
    results = {name: {"ndcg@10": score} for name, score in zip(grid, [0.7, 0.7, 0.8], strict=True)}
    assert exp.choose(results, grid, "x") == ("x", 0.1)


def test_paired_counts_and_net_change():
    a = pd.DataFrame(dict.fromkeys(exp.METRICS, [1, 1, 0, 0]))
    b = pd.DataFrame(dict.fromkeys(exp.METRICS, [0, 0, 1, 0]))
    stats = exp.compare({"a": a, "b": b}, "a", "b")
    assert (stats["gained"], stats["lost"]) == (2, 1)
    assert stats["hit@10"]["diff"] == 0.25


def test_neighbor_shortlist_matches_exhaustive_search():
    from deneyler.anlamsal import adaylar

    rng = np.random.default_rng(463)
    x = rng.random((80, 32), dtype=np.float32)
    picks = np.arange(5)
    scores = (x @ x[picks].T).max(axis=1)
    current = adaylar.top(scores, picks, 20)
    expected = adaylar.top(scores, np.r_[picks, current], 5)
    for matrix in (x, csr_matrix(x)):
        index = adaylar.neighbors(matrix, picks)
        extra = adaylar.expand(index, picks, current, [])
        np.testing.assert_array_equal(extra, expected)


def test_extra_falls_back_without_repeats_and_breaks_ties_by_id():
    from deneyler.anlamsal import adaylar

    index = {0: ([2, 3, 7, 6], [1, 1, 0.5, 0.5]), 1: ([], [])}
    assert adaylar.expand(index, [0, 1], [2, 3], [6, 4, 5, 8, 9]) == [6, 7, 4, 5, 8]


def test_wider_pool_reproduces_reference_at_twenty_and_can_recover_target():
    from deneyler.anlamsal import adaylar

    values = np.zeros((50, 5))
    values[:20, 0] = 1
    values[20:, 1] = 0.95
    ids = np.arange(50)
    plans = exp.multi.rankings(values[:20], np.eye(5), {"tekil": 0.65})
    old = exp.multi.measure(ids[:20], values[:20], np.eye(5), plans, {20})
    results = adaylar.wider_lists(ids, values, {20})
    assert results["20"] == old["tekil"]
    assert results["20"]["hit@10"] == 0
    assert results["25"]["hit@10"] == results["50"]["hit@10"] == 1
