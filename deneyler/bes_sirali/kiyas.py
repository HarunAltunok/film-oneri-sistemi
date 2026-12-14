"""Donmuş SASRec ve HSTU skorlarını aynı LambdaRank tarifiyle karşılaştır."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from deneyler.lambdarank import aday, dogrula, sirala
from filmrec.config import PROCESSED
from filmrec.models.metrics import paired_bootstrap

from .havuz import EXTRA, K, NETWORKS, inputs

# Var olan ağaç sayısı, dengeleme ve hiperparametreler tüm yöntemlerde aynı.
VARIANTS = {
    "perde": ("base", ()),
    "sas50": ("base", (0,)),
    "hstu50": ("base", (1,)),
    "both50": ("base", (0, 1)),
    "perde70": ("wide", ()),
    "both70": ("wide", (0, 1)),
    "mix70": ("mix", (0, 1)),
}
SUFFIX = ("logit", "gap", "cos_max", "cos_mean")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Dataset:
    def __init__(self, work, part):
        self.seeds, self.truth = inputs(work, part)
        with np.load(work / f"{part}_base.npz") as base, np.load(work / f"{part}_mix.npz") as mix:
            assert np.array_equal(self.seeds, base["seeds"])
            self.names = base["names"].tolist()
            self.ids = np.column_stack([base["ids"], mix["extra"]])
            self.x = np.concatenate([base["x"], mix["x"]], axis=1)
            self.nn = mix["nn"]
            self.parts = np.concatenate([base["parts"], mix["parts"]], axis=1)
            self.y = np.column_stack([base["y"], mix["y"]])
            self.sizes = base["sizes"]
            self.top = mix["top"]

    def rows(self, name):
        pool, nets = VARIANTS[name]
        if pool == "mix":
            cols = np.r_[0:K, K + EXTRA : K + 2 * EXTRA]
        else:
            cols = slice(0, K if pool == "base" else K + EXTRA)
        names = self.names.copy()
        features = [self.x[:, cols]]
        for i in nets:
            names.extend(NETWORKS[i] + "_" + suffix for suffix in SUFFIX)
            features.append(self.nn[:, cols, 4 * i : 4 * i + 4])
        return aday.Rows(
            names, self.ids[:, cols], np.concatenate(features, axis=2), self.parts[:, cols], self.y[:, cols], self.sizes
        )


def train(work, data, name):
    import lightgbm as lgb

    rows = data.rows(name)
    x, names, y, groups = sirala.train_inputs(rows, True)
    del rows
    ds = lgb.Dataset(x, label=y, group=groups, feature_name=names)
    model = lgb.train(sirala.PARAMS, ds, num_boost_round=dogrula.ROUNDS)
    path = work / f"{name}.txt"
    model.save_model(str(path))
    summary = dict(groups=len(groups), examples=len(y), positives=int(y.sum()), features=names, sha256=sha(path))
    print("Eğitim", name, len(groups), len(y), flush=True)
    return summary


def fit(work):
    data = Dataset(work, "train")
    out = {}
    for name in VARIANTS:
        if name != "perde":
            out[name] = train(work, data, name)
            dogrula.write(work / "models.json", out)


def standalone(data, i, graph):
    ids = data.top[i, :, :K]
    # Katkı göstergesi için yalnız KNN bağlantısı okunur. Sıra yalnızca ağ skorudur.
    parts = graph[data.seeds[:, None, :], ids[:, :, None]]
    return aday.Rows([], ids, None, parts, aday.labels(ids, data.truth), data.sizes)


def describe(rows, plan, seeds):
    ids = np.take_along_axis(rows.ids, plan, axis=1)
    assert ids.min() >= 0 and (np.diff(np.sort(ids, axis=1), axis=1) > 0).all()
    assert not (ids[:, :, None] == seeds[:, None, :]).any()
    stats, frame = sirala.evaluate(rows, plan)
    stats["pool_hit"] = stats.pop("hit@50")
    stats["pool_recall"] = float((rows.y.sum(axis=1) / rows.sizes).mean())
    return stats, frame.rename(columns={"hit@50": "pool_hit"}), ids


def score(model_dir, work, part):
    import lightgbm as lgb
    from scipy import sparse

    specs = json.loads((work / "models.json").read_text())
    data = Dataset(work, part)
    stats, frames, lists = {}, {}, {}
    for name in VARIANTS:
        if name == "perde":
            model = dogrula.load(model_dir)
        else:
            path = work / f"{name}.txt"
            assert sha(path) == specs[name]["sha256"]
            model = lgb.Booster(model_file=str(path))
            assert model.current_iteration() == dogrula.ROUNDS
        rows = data.rows(name)
        _, plan = dogrula.rank(model, rows)
        if part == "example":
            lists[name] = np.take_along_axis(rows.ids, plan, axis=1)
        else:
            stats[name], frames[name], lists[name] = describe(rows, plan, data.seeds)
    for i, name in enumerate(NETWORKS):
        if part == "example":
            lists[name] = data.top[i, :, :10]
            continue
        if i == 0:
            graph = sparse.load_npz(model_dir / "knn.npz").T.toarray(order="C")
        rows = standalone(data, i, graph)
        plan = np.broadcast_to(np.arange(10), (len(data.seeds), 10))
        stats[name], frames[name], lists[name] = describe(rows, plan, data.seeds)
    if part == "bench":
        # Ürünle aynı aritmetik ve aynı 9.527 profil.
        check = model_dir / "kontrol.json"
        if check.exists():
            seeds, expected = json.loads(check.read_text())
            assert np.array_equal(data.seeds, seeds) and np.array_equal(lists["perde"], expected)
        assert stats["perde"]["hit_count"] == 3965
    return stats, frames, lists


def compare(left, right):
    hit = left["hit@10"] - right["hit@10"]
    return dict(
        gained=int((hit > 0).sum()),
        lost=int((hit < 0).sum()),
        **{
            k: paired_bootstrap(left[k], right[k], n=1000, seed=90463)
            for k in ("ndcg@10", "hit@10", "recall@10", "all_five_knn", "pool_hit")
        },
    )


def select(model_dir, work):
    stats, _, _ = score(model_dir, work, "dev")
    contenders = [key for key, (_, networks) in VARIANTS.items() if networks]
    best = max(contenders, key=lambda key: stats[key]["ndcg@10"])
    record = dict(
        selection=best,
        metric="ndcg@10",
        stats=stats,
        trees=dogrula.ROUNDS,
        keep=dogrula.KEEP,
        model_hash=sha(work / "models.json"),
        perde=sha(model_dir / "lambda_gcn.txt"),
    )
    dogrula.write(work / "selection.json", record)
    print("Geliştirme", best, flush=True)


def evaluate(model_dir, work, part, winner):
    stats, frames, lists = score(model_dir, work, part)
    print(part, [(k, round(v["hit@10"], 5), round(v["ndcg@10"], 5)) for k, v in stats.items()], flush=True)
    delta = {name: compare(frame, frames["perde"]) for name, frame in frames.items() if name != "perde"}
    controls = {
        a + "_vs_" + b: compare(frames[a], frames[b])
        for a, b in [
            ("both50", "sas50"),
            ("both50", "hstu50"),
            ("both70", "perde70"),
            ("mix70", "both70"),
            ("mix70", "both50"),
        ]
    }
    mask = np.load(work / f"{part}_later.npy") == 5
    subset = {k: v.loc[mask].mean().to_dict() for k, v in frames.items()}
    after = compare(frames[winner].loc[mask], frames["perde"].loc[mask])
    return dict(
        profiles=len(mask),
        stats=stats,
        vs_perde=delta,
        controls=controls,
        five_after_fit=int(mask.sum()),
        after_fit=subset,
        after_fit_delta=after,
        same_top1=int((lists[winner][:, 0] == lists["perde"][:, 0]).sum()),
        identical=int((lists[winner] == lists["perde"]).all(axis=1).sum()),
    )


def example(model_dir, work):
    _, _, lists = score(model_dir, work, "example")
    films = pd.read_parquet(PROCESSED / "films.parquet").set_index("item")
    titles = films.title_tr.fillna(films.title_en).fillna(films.title)
    return {k: titles.loc[v[0]].tolist() for k, v in {"picks": inputs(work, "example")[0], **lists}.items()}


def final(model_dir, work):
    choice = json.loads((work / "selection.json").read_text())
    assert choice["model_hash"] == sha(work / "models.json") and choice["perde"] == sha(model_dir / "lambda_gcn.txt")
    winner = choice["selection"]
    network_info = {}
    for name in NETWORKS:
        path = Path(__file__).resolve().parents[1] / "sinir_agi" / "sonuclar" / name / "model.pt"
        digest = sha(path)
        errors = []
        for part in ("train", "dev", "bench", "fresh", "example"):
            with np.load(work / f"{part}_{name}.npz") as z:
                assert str(z["sha256"]) == digest
                errors.append(float(z["max_error"]))
        network_info[name] = dict(sha256=digest, max_error=max(errors))
    report = dict(
        networks=network_info,
        groups=json.loads((work / "profiles.json").read_text()),
        development=choice,
        primary="fresh",
        params=sirala.PARAMS,
    )
    for part in ("fresh", "bench"):
        report[part] = evaluate(model_dir, work, part, winner)
    report["example"] = example(model_dir, work)
    dogrula.write(work / "results.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("stage", choices=["fit", "select", "final"])
    args = parser.parse_args()
    if args.stage == "fit":
        fit(args.work)
    elif args.stage == "select":
        select(args.model, args.work)
    else:
        final(args.model, args.work)
