import json
import subprocess

import numpy as np
import pandas as pd
import pytest
import torch
from scipy import sparse

from . import __main__ as runner
from . import teslim
from .model import adjacency, negatives, propagate, recommend
from .paket import CONFIG, best, done, verify
from .veri import Data, profiles, split


def test_previous_groups_excluded():
    dev = np.arange(10)
    pool = np.arange(10, 100)
    for seed in (42, 463, 2026, 120463):
        pool = np.setdiff1d(pool, np.random.default_rng(seed).choice(pool, 10, replace=False))
    train, holdout = split(100, dev)
    assert len(train) == 80 and len(holdout) == 10
    assert not set(train).intersection(np.r_[dev, holdout])
    assert set(holdout).issubset(pool)


def test_last_five_and_strict_future():
    fit = pd.DataFrame({"user": [1] * 7, "item": range(7), "ts": range(7), "rating": [4] * 6 + [1]})
    val = pd.DataFrame({"user": [1, 1, 1], "item": [8, 9, 10], "ts": [6, 7, 8], "rating": [5, 4, 3]})
    picks, truth = profiles(fit, val)
    assert picks.tolist() == [[1, 2, 3, 4, 5]] and truth == [{9}]


def test_sparse_gradient_matches_dense():
    graph = adjacency(sparse.csr_matrix([[1, 1, 0], [0, 1, 0]], dtype=np.float32), "cpu")
    a = graph.to_dense()
    assert torch.equal(a, a.T) and not a[-1].any()
    assert a[0, 3].item() == pytest.approx(0.5)
    x = torch.randn(5, 4, requires_grad=True)
    expected = (x + a @ x + a @ a @ x) / 3
    z = propagate(graph, x, 2)
    torch.testing.assert_close(z, expected)
    torch.testing.assert_close(torch.autograd.grad(z.square().sum(), x)[0],
                               torch.autograd.grad(expected.square().sum(), x)[0])


def test_negative_never_liked():
    matrix = sparse.csr_matrix([[1, 1, 0], [0, 1, 1]])
    rows = np.repeat([0, 1], 100)
    actual = negatives(matrix, rows, np.random.default_rng(0))
    np.testing.assert_array_equal(actual, np.repeat([2, 0], 100))


def test_recommend_excludes_missing_and_selected():
    x = torch.tensor([[1., 0.]] * 5 + [[0., 0.], [0., 1.], [1., 0.]])
    ids = recommend(x, np.array([[0, 1, 2, 3, 4]]), 3)
    assert ids.tolist() == [[7, 6, -1]]
    assert (recommend(torch.zeros_like(x), np.arange(5)[None], 2) == -1).all()


def test_early_stop_and_tie_break():
    history = [{"epoch": i + 1, "hit50": hit, "ndcg10": n}
               for i, (hit, n) in enumerate([(0.5, 0.1), (0.5, 0.2), (0.4, 0.3), (0.4, 0.4)])]
    assert best(history)["epoch"] == 2
    assert done(history, dict(CONFIG, patience=2))
    assert not done(history[:-1], dict(CONFIG, patience=2))


def test_interruption_resume_and_export(tmp_path, monkeypatch):
    torch.set_num_threads(2)
    likes = sparse.csr_matrix(np.tile(np.eye(8, dtype=np.float32), (1, 8)))
    data = Data(likes, np.arange(5)[None], [{9}], {"movies": 64, "active_movies": 64, "dev_profiles": 1})
    config = dict(CONFIG, epochs=2, dim=8, batch=32)
    path = tmp_path / "train.pt"
    out = tmp_path / "out"
    original = runner.atomic

    def interrupt(file, write):
        original(file, write)
        raise InterruptedError

    with monkeypatch.context() as ctx:
        ctx.setattr(runner, "atomic", interrupt)
        with pytest.raises(InterruptedError):
            runner.train(data, config, "cpu", path, out)
    assert path.exists() and not out.exists()
    runner.train(data, config, "cpu", path, out)
    runner.train(data, config, "cpu", tmp_path / "ref.pt", tmp_path / "ref")
    actual, meta = verify(out, data.info, config)
    expected, other = verify(tmp_path / "ref", data.info, config)
    np.testing.assert_array_equal(actual, expected)
    assert meta["history"] == other["history"]
    with pytest.raises(ValueError):
        verify(out)  # Deneme paketi teslim için geçersiz.
    with (out / "filmler.npz").open("ab") as stream:
        stream.write(b"invalid")
    with pytest.raises(ValueError, match="SHA-256"):
        verify(out, data.info, config)


def test_only_results_reach_local_remote(tmp_path, monkeypatch):
    root, remote = tmp_path / "repo", tmp_path / "remote.git"
    root.mkdir()
    monkeypatch.setattr(teslim, "ROOT", root)
    monkeypatch.setattr(teslim, "OUT", root / "sonuc")
    monkeypatch.setattr(teslim, "verify", lambda: None)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "no-global-config"))
    git = teslim.git
    subprocess.run(["git", "init", "--bare", str(remote)], check=True)
    git("init", "-b", "lightgcn")
    git("config", "user.email", "local@example.org")
    git("config", "user.name", "Local Test")
    git("commit", "--allow-empty", "-m", "base")
    git("remote", "add", "origin", str(remote))
    git("push", "-u", "origin", "lightgcn")
    teslim.OUT.mkdir()
    for file in teslim.NAMES:
        (teslim.OUT / file).write_text(json.dumps({}))
    (root / "private.pt").write_text("local")
    git("add", "private.pt")
    with pytest.raises(SystemExit):
        teslim.main()
    git("restore", "--staged", "private.pt")
    teslim.main()
    teslim.main()
    assert set(git("ls-tree", "-r", "--name-only", "origin/lightgcn").splitlines()) == {
        "sonuc/" + name for name in teslim.NAMES}
