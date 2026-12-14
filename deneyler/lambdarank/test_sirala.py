import sys
from types import SimpleNamespace

import numpy as np
from filmrec.config import ROOT

sys.path.insert(0, str(ROOT))
from deneyler.lambdarank import aday, graf, sirala  # noqa: E402


def test_split_preserves_previous_final_and_keeps_new_users_out():
    dev = np.arange(10)
    groups = graf.groups(120, dev)
    assert [len(g) for g in groups] == [70, 30, 10, 10]
    np.testing.assert_array_equal(np.sort(np.concatenate(groups)), np.arange(120))
    pool = np.arange(10, 120)
    for seed in [42, 463, 2026, 120463, 60463]:
        pool = np.setdiff1d(pool, np.random.default_rng(seed).choice(pool, 10, replace=False))
    assert set(groups[-1]) <= set(pool)


def toy():
    rng = np.random.default_rng(42)
    n = 110
    a = rng.random((n, 7), dtype=np.float32)
    return SimpleNamespace(
        knn=rng.random((n, n), dtype=np.float32),
        light=a,
        genome=a,
        text=a,
        genres=a,
        counts=np.arange(n) + 1,
        mean=np.ones(n),
        like_rate=np.ones(n),
        year=np.arange(n) + 1900,
        directors=aday.pad_codes([[]] * n),
        language=np.full(n, -1),
    )


def test_labels_cannot_change_pool_or_features():
    c = toy()
    seeds = np.arange(10).reshape(2, 5)
    r = aday.build(c, (seeds, [{7}, {10}]))
    b = aday.build(c, (seeds, [{15, 40}, {49}]))
    np.testing.assert_array_equal(r["knn"].ids[:, :40], r["karma"].ids[:, :40])
    for key, rows in r.items():
        np.testing.assert_array_equal(rows.x, b[key].x)
        np.testing.assert_array_equal(rows.ids, b[key].ids)
        for j, ids in enumerate(rows.ids):
            assert len(set(ids)) == 50 and set(ids).isdisjoint(seeds[j])
            np.testing.assert_allclose(rows.parts[j], c.knn[seeds[j]][:, ids].T)
        assert not rows.x[:, :, rows.names.index("dil")].any()
        assert not rows.x[:, :, rows.names.index("yonetmen")].any()
        _, names = sirala.matrix(rows, False)
        assert not any(name.startswith("gcn_") for name in names)


def test_empty_and_short_pool_never_introduce_padding_hits():
    c = toy()
    c.knn[:] = 0
    c.knn[0, 10:12] = 1
    rows = aday.build(c, (np.arange(10).reshape(2, 5), [{10, 109}, {1}]))
    a = rows["knn"]
    assert a.ids[0, :3].tolist() == [10, 11, -1]
    assert (a.ids[1] == -1).all()
    x, _, y, groups = sirala.train_inputs(a, True)
    assert len(x) == 2 and y.tolist() == [1, 0] and groups.tolist() == [2]
    order = sirala.baseline(a)
    stats, f = sirala.evaluate(a, order)
    assert stats["hit@10"] == 0.5
    assert stats["recall@10"] == 0.25
    assert np.isclose(f["ndcg@10"].iloc[0], 1 / (1 + 1 / np.log2(3)))
    assert (rows["karma"].ids >= 0).sum(axis=1).tolist() == [12, 10]


def test_stable_ties_and_different_group_sizes():
    picks = np.arange(10).reshape(2, 5)
    r = aday.build(toy(), (picks, [{90}, {19}]))["knn"]
    order = sirala.order_by(r, np.zeros(100))
    np.testing.assert_array_equal(order, np.tile(np.arange(10), (2, 1)))
    r.y[0] = 1
    r.y[1] = 0
    r.y[1, 0] = 1
    r.ids[1, 38:] = -1
    x, _, y, lengths = sirala.train_inputs(r, True)
    assert lengths.tolist() == [38] and len(x) == len(y) == 38


def test_feature_batching_and_no_label_effect_on_input():
    c = toy()
    seeds = np.arange(10).reshape(2, 5)
    ids = np.tile(np.arange(10, 60), (2, 1))
    ref = np.log1p(c.counts[seeds]).mean(axis=1, keepdims=True)
    for i in range(2):
        names, x, _ = aday.features(c, seeds, ids, ref)
        single, y, _ = aday.features(c, seeds[i : i + 1], ids[i : i + 1], ref[i : i + 1])
        assert names == single and len(names) == 30
        np.testing.assert_allclose(x[i], y[0], rtol=1e-5, atol=1e-6)


def test_ranking_serialization(tmp_path):
    import importlib.util
    import subprocess

    import pytest

    if importlib.util.find_spec("lightgbm") is None:
        pytest.skip("LightGBM deney bağımlılığı kurulmamış.")
    # Diğer testlerin PyTorch çalışma zamanı ile LightGBM aynı süreçte çakışabiliyor.
    subprocess.run([sys.executable, "-B", "-m", "deneyler.lambdarank.test_sirala", str(tmp_path)], cwd=ROOT, check=True)


def check_serialization(tmp_path):
    import lightgbm as lgb

    c = toy()
    seeds = np.arange(10).reshape(2, 5)
    rows = aday.build(c, (seeds, [{8}, {10}]))["knn"]
    rows.y[:] = 0
    rows.y[:, :5] = 1
    x, names, y, group = sirala.train_inputs(rows, True)
    dataset = lgb.Dataset(x, label=y, group=group, feature_name=names)
    model = lgb.train(dict(sirala.PARAMS, min_data_in_leaf=2), dataset, num_boost_round=5)
    out = tmp_path / "model.txt"
    model.save_model(str(out))
    loaded = lgb.Booster(model_file=str(out))
    assert loaded.feature_name() == names
    np.testing.assert_allclose(model.predict(x, num_threads=1), loaded.predict(x, num_threads=1))


if __name__ == "__main__":
    from pathlib import Path

    check_serialization(Path(sys.argv[1]))


def test_last_positions_preserve_prefix_and_use_first_best_match():
    from deneyler.lambdarank.denge import complete

    parts = np.zeros((1, 14, 5))
    parts[:, :10, 0] = 1
    parts[:, 10, 1:3] = 1
    parts[:, 11, 1:3] = 1
    parts[:, 12, 3:] = 1
    parts[:, 13, :] = 1
    order = np.arange(14)[None]
    valid = order != 13
    assert complete(order, parts, valid).tolist() == [[*range(9), 10]]
    assert complete(order, parts, valid, keep=8).tolist() == [[*range(8), 10, 12]]


def test_eighth_group_and_fixed_training_users():
    first = np.arange(10)
    old = graf.groups(120, first)
    new = graf.groups(120, first, fresh=True)
    for a, b in zip(old[1:3], new[1:3], strict=True):
        np.testing.assert_array_equal(a, b)
    pool = np.arange(10, 120)
    for seed in (42, 463, 2026, 120463, 60463, 70463):
        pool = np.setdiff1d(pool, np.random.default_rng(seed).choice(pool, 10, replace=False))
    assert set(new[-1]) <= set(pool)
    np.testing.assert_array_equal(np.sort(np.concatenate(new)), np.arange(120))


def test_covered_prefix_preserves_list():
    from deneyler.lambdarank.denge import complete

    order = np.arange(14)[None, ::-1]
    parts = np.ones((1, 14, 5))
    actual = complete(order, parts, order >= 0, keep=8)
    np.testing.assert_array_equal(actual, order[:, :10])


def test_browser_dot_and_gate():
    from deneyler.lambdarank.dogrula import passed

    c = toy()
    seeds = np.arange(5)[None, :]
    ids = np.arange(6, 14)[None, :]
    ref = np.log1p(c.counts[seeds]).mean(axis=1, keepdims=True)
    names, x, _ = aday.features(c, seeds, ids, ref, browser=True)
    sims = [sum(float(a) * float(b) for a, b in zip(c.light[6], c.light[i], strict=True)) for i in seeds[0]]
    assert x[0, 0, names.index("gcn_max")] == np.float32(max(sims))
    gain = {k: {"ci_low": 0.001} for k in ("ndcg@10", "hit@10", "all_five_knn")}
    assert passed(gain, gain)
    for key, limit in [("hit@10", -0.01), ("ndcg@10", -0.0015), ("all_five_knn", 0.0)]:
        assert not passed({**gain, key: {"ci_low": limit}}, gain)
