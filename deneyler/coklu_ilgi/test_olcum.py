import sys

import numpy as np
from scipy.sparse import csc_matrix

from filmrec.config import ROOT

sys.path.insert(0, str(ROOT))
from deneyler.coklu_ilgi import olcum as exp  # noqa: E402


def test_groups_share_a_bridge_film():
    a, b = np.eye(2)
    x = np.array([a, a, b, b, (a + b) / np.sqrt(2)])
    hard, soft = exp.interests(x)
    assert hard.shape == soft.shape == (5, 2)
    np.testing.assert_allclose(soft.sum(axis=1), 1)
    assert np.all(soft[-1] > 0)


def test_missing_genome_is_its_own_group():
    x = np.ones((5, 4)) * 0.5
    x[1] = 0
    hard, soft = exp.interests(x)
    assert hard.shape[1] == 2
    np.testing.assert_array_equal(soft[1], hard[1])
    assert soft[1] @ soft[0] == 0


def test_new_cohort_disjoint_from_both_previous_cohorts():
    first = np.arange(50)
    second = np.random.default_rng(42).choice(np.arange(50, 300), 50, replace=False)
    new = exp.cohorts(300, first)
    assert len(set(new)) == 50
    assert not set(new).intersection(np.r_[first, second])
    np.testing.assert_array_equal(exp.cohorts(300, first), new)


def test_single_group_and_zero_penalty_keep_the_order():
    scores = np.linspace(1, 0.1, 15)
    np.testing.assert_array_equal(exp.rerank(scores, np.ones((15, 1)), 0.65), np.arange(10))
    np.testing.assert_array_equal(exp.rerank(scores, np.eye(15), 0), np.arange(10))


def test_penalty_changes_second_recommendation_without_repeats():
    scores = np.array([1.0, 0.99, 0.98])
    share = np.array([[1, 0], [1, 0], [0, 1]])
    np.testing.assert_array_equal(exp.rerank(scores, share, 0.35), [0, 2, 1])


def test_match_previous_protocol_and_exclude_seen():
    rng = np.random.default_rng(18)
    matrix = rng.random((75, 75), dtype=np.float32)
    matrix[matrix < 0.8] = 0
    graph = csc_matrix(matrix)
    picks = np.arange(5)
    exclude = [8, 13]
    target = {12, 19, 22, 33, 48, 58, 61}
    ids, values = exp.candidates(graph, picks, exclude)
    assert len(ids) == 20 and not set(ids).intersection([*picks, *exclude])
    plans = exp.rankings(values, np.eye(5), {})
    out = exp.measure(ids, values, np.eye(5), plans, target)
    ref = exp.base.compare(graph, picks, target, exclude)
    for method in ("hibrit", "ilk_20"):
        for metric in ("ndcg@10", "hit@10", "recall@10", "all_five"):
            assert out[method][metric] == ref[method][metric]


def test_empty_pool_does_not_generate_hits():
    graph = csc_matrix((30, 30))
    ids, values = exp.candidates(graph, np.arange(5), [])
    plans = exp.rankings(values, np.eye(5), {"genome": 0.15})
    out = exp.measure(ids, values, np.eye(5), plans, {10})
    assert out["genome"]["ndcg@10"] == out["genome"]["all_five"] == 0
