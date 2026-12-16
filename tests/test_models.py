"""Model katmaninin birim testleri (sentetik veri)."""
import json

import numpy as np
import pandas as pd
import pytest
import scipy.sparse as sp

from filmrec.models.knn import ItemKNN, Popularity, UserKNN
from filmrec.models.metrics import evaluate_ranking, paired_bootstrap, topk
from filmrec.models.similarity import Components, compute_components, neighbor_graph
from filmrec.recommend import Recommender


def toy():
    # 6 kullanici x 5 film. 0-1 birlikte begeniliyor, 3-4 birlikte. Film 2'yi kimse puanlamamis (yeni film).
    R = np.array([
        [5, 5, 0, 1, 1],
        [4, 5, 0, 2, 1],
        [5, 4, 0, 1, 2],
        [1, 1, 0, 5, 5],
        [2, 1, 0, 4, 5],
        [1, 2, 0, 5, 4],
    ], dtype=np.float32)
    # Genome: film 2 icerikce film 0'a cok benzer
    G = np.array([[1, 0, 0, .9], [1, .1, 0, .8], [.95, 0, .05, .9], [0, 1, 1, 0], [0, .9, 1, .1]], np.float32)
    return sp.csr_matrix(R), G


def test_components_shapes_and_cold_film():
    R, G = toy()
    C = compute_components(R, G, np.arange(5))
    assert C.S_cf.shape == C.N.shape == C.S_g.shape == (5, 5)
    assert C.N[2].sum() == 0                       # film 2'nin ortak izleyicisi yok
    assert C.S_cf[0, 1] > C.S_cf[0, 3]             # davranis: 0, 1'e benzer


def test_gamma_zero_is_classic_and_cold_film_gets_content_neighbors():
    R, G = toy()
    C = compute_components(R, G, np.arange(5))
    classic = neighbor_graph(C, k=2, shrink=1.0, gamma=0.0).toarray()
    hybrid = neighbor_graph(C, k=2, shrink=1.0, gamma=1.0).toarray()
    assert classic[2].sum() == 0                   # klasik KNN yeni filme komsu bulamaz
    assert hybrid[2].argmax() in (0, 1)            # hibrit, icerikten film 0/1'i bulur


def test_item_knn_recommends_neighbor_of_liked():
    R, G = toy()
    C = compute_components(R, G, np.arange(5))
    m = ItemKNN(C, k=3, shrink=0, gamma=0).fit(R)
    row = sp.csr_matrix(np.array([[5, 0, 0, 1, 0]], np.float32))
    s = m.score(row)[0]
    assert s[1] > s[4]


def test_recency_weight_reduces_old_ratings():
    R, G = toy()
    ts = R.copy()
    ts.data = np.arange(ts.nnz, dtype=np.float64) * 86400 * 100     # her puan 100 gun arayla
    C = compute_components(R, G, np.arange(5))
    m = ItemKNN(C, k=3, shrink=0, gamma=0, tau=30).fit(R, ts=ts)
    with_decay = m.score(R[:1], self_idx=np.array([0]))
    m.tau = None
    without = m.score(R[:1], self_idx=np.array([0]))
    assert not np.allclose(with_decay, without)


def test_user_knn_runs_and_excludes_self():
    R, _ = toy()
    m = UserKNN(k=2, pool=6, shrink=0).fit(R)
    s = m.score(R[:2], self_idx=np.array([0, 1]))
    assert s.shape == (2, 5) and np.isfinite(s).all()


def test_topk_excludes_seen_and_respects_allowed():
    R, _ = toy()
    scores = np.tile(np.arange(5, dtype=np.float32), (6, 1))
    allowed = np.array([True, True, True, False, False])
    rec = topk(scores, R, 1, allowed=allowed)                 # her kullanici 0,1,3,4'u gormus
    assert (rec[:, 0] == 2).all()                             # gorulmemis ve izinli tek film: 2


def test_evaluate_and_bootstrap():
    R, _ = toy()
    test = pd.DataFrame({"user": [0, 3], "item": [2, 2], "rating": [5.0, 4.0]})
    e = evaluate_ranking(Popularity().fit(R), R, test, np.array([0, 3]), k=1)
    assert e["n_users"] == 2 and 0 <= e["ndcg@1"] <= 1
    a = pd.Series([0.2, 0.3, 0.4], index=[1, 2, 3])
    b = pd.Series([0.1, 0.1, 0.1], index=[1, 2, 3])
    r = paired_bootstrap(a, b, n=200)
    assert r["diff"] == pytest.approx(0.2) and r["significant"]


def test_recommender_package_roundtrip(tmp_path):
    items = pd.DataFrame({
        "item": [0, 1, 2], "title": ["A", "B", "C"],
        "title_en": [None] * 3, "title_tr": [None, "Be", None], "alt_title": [None] * 3,
        "year": pd.array([2000, 2001, 2022], dtype="Int64"), "genres": [["Drama"], ["Drama"], ["Sci-Fi"]],
        "genome_tags": [["x", "y"], ["x", "z"], []], "has_genome": [True, True, False],
        "poster_path": [None] * 3, "n_ratings": [10, 5, 0], "pop_rank": [1, 2, 3],
    })
    nb = pd.DataFrame({"item": [0, 1], "neighbor": [1, 0], "rank": [1, 1], "sim": [0.5, 0.5],
                       "sim_cf": [0.5, 0.5], "sim_content": [0.1, 0.1], "n_common": [100, 100],
                       "w_behavior": [0.9, 0.9]})
    items.to_parquet(tmp_path / "items.parquet")
    nb.to_parquet(tmp_path / "neighbors.parquet")
    (tmp_path / "model_card.json").write_text(json.dumps({"global_mean": 3.5}))
    rec = Recommender(tmp_path)
    assert rec.search("be") == [1]                                  # Turkce baslikta da arar
    out = rec.recommend({0: 5.0}, n=5)
    assert [o["item"] for o in out] == [1]
    assert out[0]["because"][0]["kind"] == "davranis" and out[0]["because"][0]["shared_tags"] == ["x"]


def test_components_dataclass_without_genome():
    R, _ = toy()
    C = compute_components(R, None, None)
    assert isinstance(C, Components) and C.S_g is None
    g = neighbor_graph(C, k=2, shrink=1.0, gamma=1.0)
    assert g.shape == (5, 5)


def test_gamma_cold_changes_only_unrated_film_pairs():
    R, G = toy()
    C = compute_components(R, G, np.arange(5))
    from filmrec.models.similarity import blend_rows
    base = blend_rows(C, slice(0, 5), shrink=1.0, gamma=0.25)
    cold = blend_rows(C, slice(0, 5), shrink=1.0, gamma=0.25, gamma_cold=4.0, unrated=C.unrated)
    warm = np.ix_([0, 1, 3, 4], [0, 1, 3, 4])
    assert np.allclose(base[warm], cold[warm])              # puanli filmler arasi ayni
    assert np.abs(cold[2]).sum() > np.abs(base[2]).sum()    # yeni filmin benzerlikleri guclenir


def _toy_films():
    return pd.DataFrame({
        "keywords": [["space", "alien"], ["space", "robot"], ["love", "wedding"], ["love", "paris"],
                     ["space", "alien", "robot"]],
        "genres_tmdb": [["Science Fiction"], ["Science Fiction"], ["Romance"], ["Romance"], ["Science Fiction"]],
        "directors": [["A"], ["A"], ["B"], ["B"], ["A"]],
        "cast": [["x", "y"], ["x"], ["z"], ["z", "w"], ["x"]],
        "original_language": ["en"] * 5,
        "year": pd.array([1990, 1995, 2000, 2001, 2022], dtype="Int64"),
        "overview_en": ["aliens attack earth in space", "robots in space station", "a wedding love story",
                        "love in paris romance", "aliens and robots fight in space"],
    })


@pytest.mark.parametrize("method", ["ridge", "knn", "ensemble"])
def test_genome_predictor_follows_text_similarity(method):
    from filmrec.models.genome_text import GenomePredictor, text_features
    X = text_features(_toy_films())
    G = np.array([[1, 0], [.9, .1], [0, 1], [.1, .9]], np.float32)       # 0-1 bilim kurgu, 2-3 romantik
    m = GenomePredictor(method=method, pca_components=1, knn_k=2).fit(X[:4], G)
    p = m.predict(X[4:])[0]                                              # film 4: uzay + uzayli + robot
    assert p[0] > p[1]


def test_recommender_new_releases_shelf(tmp_path):
    items = pd.DataFrame({
        "item": [0, 1, 2], "title": ["Eski A", "Eski B", "Yeni C"],
        "title_en": [None] * 3, "title_tr": [None] * 3, "alt_title": [None] * 3,
        "year": pd.array([2000, 2001, 2023], dtype="Int64"), "genres": [["Drama"]] * 3,
        "genome_tags": [["x"], ["x"], ["x", "tahmini"]], "has_genome": [True, True, False],
        "source": ["movielens", "movielens", "tmdb_new"], "poster_path": [None] * 3,
        "n_ratings": [10, 5, 0], "pop_rank": [1, 2, 3], "vote_count": [0, 0, 900],
    })
    nb = pd.DataFrame({"item": [0, 1, 2, 2], "neighbor": [1, 0, 0, 1], "rank": [1, 1, 1, 2],
                       "sim": [0.5, 0.5, 0.2, 0.1], "sim_cf": [0.5, 0.5, 0, 0], "sim_content": [0.1, 0.1, 0.8, 0.4],
                       "n_common": [100, 100, 0, 0], "w_behavior": [0.9, 0.9, 0, 0]})
    items.to_parquet(tmp_path / "items.parquet")
    nb.to_parquet(tmp_path / "neighbors.parquet")
    (tmp_path / "model_card.json").write_text(json.dumps({"global_mean": 3.5}))
    rec = Recommender(tmp_path)
    shelf = rec.new_releases({0: 5.0}, n=5)
    assert [r["item"] for r in shelf] == [2] and shelf[0]["is_new"]
    assert shelf[0]["because"][0]["kind"] == "icerik"                     # puani yok -> gerekce icerik
    assert "tahmini" in shelf[0]["tags"]
