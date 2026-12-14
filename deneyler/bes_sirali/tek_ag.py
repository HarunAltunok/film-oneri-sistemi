"""Ana sonuçlardan sonra keşif. Aynı 70 aday bütçesini tek bir sinir ağıyla kullan."""

import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np

from deneyler.lambdarank import aday, dogrula, sirala

from . import havuz, kiyas


def single(c, work, part, data, index):
    name = havuz.NETWORKS[index]
    network = havuz.network_data(work, part, name, data.seeds)
    base = data.ids[:, : havuz.K]
    # İki sıra da aynıysa sıradaki ilk 20 farklı aday alınır.
    top = network[2]
    extra = havuz.extend(base, top, top)
    ids = np.column_stack([base, extra])
    assert not (ids[:, :, None] == data.seeds[:, None, :]).any()
    assert all(len(set(row[row >= 0])) == (row >= 0).sum() for row in ids)
    _, x, parts = havuz.base_features(c, data.seeds, extra, part != "train")
    first = data.rows(("sas50", "hstu50")[index])
    x = np.concatenate([x, havuz.network_features(data.seeds, extra, network)], axis=2)
    return aday.Rows(
        first.names,
        ids,
        np.concatenate([first.x, x], axis=1),
        np.concatenate([first.parts, parts], axis=1),
        aday.labels(ids, data.truth),
        data.sizes,
    )


def run(model_dir, work):
    c = aday.Catalog(model_dir)
    results = {}
    for part in ("train", "dev", "fresh", "bench"):
        data = kiyas.Dataset(work, part)
        if part != "train":
            ref = data.rows("mix70")
            _, plan = dogrula.rank(lgb.Booster(model_file=str(work / "mix70.txt")), ref)
            _, reference, _ = kiyas.describe(ref, plan, data.seeds)
        results[part] = {}
        for i, name in enumerate(havuz.NETWORKS):
            rows = single(c, work, part, data, i)
            path = work / f"only_{name}.txt"
            if part == "train":
                x, names, y, groups = sirala.train_inputs(rows, True)
                ds = lgb.Dataset(x, label=y, group=groups, feature_name=names)
                net = lgb.train(sirala.PARAMS, ds, num_boost_round=dogrula.ROUNDS)
                net.save_model(str(path))
                results[part][name] = dict(sha256=kiyas.sha(path), groups=len(groups), rows=len(y))
                del x, ds, net
            else:
                _, plan = dogrula.rank(lgb.Booster(model_file=str(path)), rows)
                stats, frame, _ = kiyas.describe(rows, plan, data.seeds)
                results[part][name] = dict(stats=stats, mix70_minus_single=kiyas.compare(reference, frame))
            print(part, name, results[part][name].get("stats"), flush=True)
            del rows
        dogrula.write(work / "explore.json", results)
        del data


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
