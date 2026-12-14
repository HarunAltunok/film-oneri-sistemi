"""Ham veriye gerek duymayan kontroller."""
import numpy as np
import pandas as pd
import scipy.sparse as sp

from deney import alternatives, compare, profiles


def test_time_boundary_and_five_likes():
    history = pd.DataFrame({
        "user": [0] * 7 + [1] * 4,
        "item": range(11),
        "ts": range(11),
        "rating": [4, 5, 5, 4, 4, 4, 1] + [5] * 4,
    })
    future = pd.DataFrame({
        "user": [0, 0, 0, 1], "item": [11, 12, 13, 14], "ts": [6, 7, 8, 11], "rating": [5, 4, 3, 5],
    })
    picks, truth, past = profiles(history, future)
    assert picks.to_dict() == {0: [1, 2, 3, 4, 5]}
    assert truth[0] == {12}
    assert 6 in past[0]


def test_rank_limit_and_score_floor():
    scores = np.arange(30, 9, -1)
    support = np.zeros((21, 5), dtype=bool)
    support[:, 0] = True
    support[11, 1] = True   # 19 / 21 >= %90
    support[19, 1:3] = True
    support[20, 1:4] = True
    assert alternatives(scores, support) == {"hibrit": 9, "serbest": 20, "ilk_20": 19, "yuzde_90": 11}


def test_tied_gain_keeps_original():
    scores = np.ones(14)
    support = np.zeros((14, 5), dtype=bool)
    support[:, 0] = True
    support[9, 1] = support[10, 2] = True
    assert set(alternatives(scores, support).values()) == {9}


def test_actual_hits_and_hidden_films():
    graph = np.zeros((16, 16))
    graph[:15, 0] = np.arange(15, 0, -1)
    graph[15, 1] = 0.5
    graph = sp.csc_matrix(graph)
    data = compare(graph, range(5), {15}, [])
    assert data["hibrit"]["hit@10"] == 0
    assert data["ilk_20"]["hit@10"] == 1
    assert np.isclose(data["ilk_20"]["ndcg@10"], 1 / np.log2(11))
    assert data["ilk_20"]["original_rank"] == 11
    assert data["ilk_20"]["represented"] == 2
    assert compare(graph, range(5), {15}, [15])["ilk_20"]["hit@10"] == 0


def test_no_positive_candidates():
    data = compare(sp.csc_matrix((12, 12)), range(5), {11}, [])
    for row in data.values():
        assert row["original_rank"] == row["represented"] == row["ndcg@10"] == 0
