"""Eski Perde ayrımı ve ilk sekiz değerlendirme grubunun dışından ek zaman testi."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from deneyler.bes_film import deney as base
from deneyler.coklu_ilgi import olcum as multi
from deneyler.lambdarank import graf
from filmrec.config import INTERIM, PROCESSED

SEED = 90463
EXAMPLE = [8523, 9077, 9790, 9951, 11239]


def groups():
    graph, train, dev, bench = graf.split(fresh=True)
    pool = np.arange(len(pd.read_parquet(INTERIM / "users.parquet", columns=["user"])))
    old = pd.read_parquet(PROCESSED / "eval_users.parquet")["user"].to_numpy()
    pool = np.setdiff1d(pool, old)
    for seed in (42, 463, 2026, 120463, 60463, 70463, 80463):
        block = np.random.default_rng(seed).choice(pool, len(old), replace=False)
        pool = np.setdiff1d(pool, block)
    assert np.array_equal(np.sort(block), bench)
    fresh = np.sort(np.random.default_rng(SEED).choice(pool, len(old), replace=False))
    assert np.isin(fresh, graph).all()
    return {"train": train, "dev": dev, "bench": bench, "fresh": fresh}


def profiles(users):
    fit = multi.read_events("fit", users)
    val = multi.read_events("val", users)
    test = multi.read_events("test", users)
    history = pd.concat([fit, val], ignore_index=True)
    picks, targets, past = base.profiles(history, test)
    ids = picks.index.intersection(targets.index).sort_values()
    selected = np.sort(np.stack(picks.loc[ids]), axis=1)
    truth = targets.loc[ids].tolist()
    assert all(t.isdisjoint(s) for t, s in zip(truth, past.loc[ids], strict=True))
    # Kaç girdi filmi donmuş ağların eğitim döneminden sonra puanlandı?
    later = val[(val.rating >= 4) & (val.ts > val.user.map(fit.groupby("user").ts.max()))]
    counts = later.groupby("user").size().reindex(ids, fill_value=0).clip(upper=5).to_numpy()
    trained = fit.groupby("user").size().reindex(ids, fill_value=0).to_numpy() >= 2
    return selected, truth, counts, trained


def prepare(work):
    work.mkdir(exist_ok=True, parents=True)
    np.save(work / "example_picks.npy", np.array([EXAMPLE]))
    summary = {}
    for name, users in groups().items():
        selected, truth, counts, trained = profiles(users)
        np.save(work / f"{name}_picks.npy", selected)
        np.save(work / f"{name}_later.npy", counts)
        (work / f"{name}_truth.json").write_text(json.dumps([sorted(map(int, t)) for t in truth]))
        summary[name] = dict(
            users=len(users),
            profiles=len(selected),
            trained=int(trained.sum()),
            five_after_fit=int((counts == 5).sum()),
        )
        print(name, summary[name], flush=True)
    (work / "profiles.json").write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
