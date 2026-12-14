"""50 hibrit KNN + 20 SASRec adayıyla yerel çıkarım ve süre kontrolü."""

import json
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import numpy as np

from . import havuz, kiyas
from deneyler.lambdarank import aday, dogrula

FINAL = "only_sasrec"
NETWORK_COUNT = {"perde": 0, FINAL: 1, "mix70": 2}


def worker():
    # PyTorch ile LightGBM farklı OpenMP çalışma zamanları kullanabiliyor.
    import torch
    from .vektor import encode, load

    torch.set_num_threads(4)
    nets = []
    for name in sys.argv[2:]:
        net, digest = load(name)
        nets.append(net)
        np.save(Path(sys.argv[1]) / f"{name}.npy", net.film_vektorleri().detach().numpy())
        print(digest, flush=True)
    with torch.inference_mode():
        for line in sys.stdin:
            count, picks = json.loads(line)
            x = torch.tensor([picks], dtype=torch.long)
            print(json.dumps([encode(net, x)[0].tolist() for net in nets[:count]]), flush=True)


@contextmanager
def local_engine(base, models, *, comparisons=False):
    """Normal kullanımda tek ağ ve tek sıralayıcı yükle. Diğerleri yalnızca deney için."""
    import lightgbm as lgb

    if not comparisons:
        hashes = json.loads((base / "secim.json").read_text())["hashes"]
        for filename in ("knn.npz", "light.npy", "pop.npz", "stats.json"):
            if kiyas.sha(base / filename) != hashes[filename]:
                raise ValueError(f"Beklenmeyen katalog dosyası: {filename}")
    catalog = aday.Catalog(base)
    manifest = json.loads(Path(__file__).with_name("sonuclar.json").read_text())
    tables = []
    networks_to_load = havuz.NETWORKS if comparisons else ("sasrec",)
    rankers = {"perde": dogrula.load(base)} if comparisons else {}
    specs = {FINAL: manifest["exploration"]["train"]["sasrec"]}
    if comparisons:
        specs["mix70"] = manifest["models"]["mix70"]
    for name, spec in specs.items():
        if kiyas.sha(models / f"{name}.txt") != spec["sha256"]:
            raise ValueError(f"Beklenmeyen sıralayıcı: {name}")
        rankers[name] = lgb.Booster(model_file=str(models / f"{name}.txt"))
    with (
        TemporaryDirectory() as folder,
        subprocess.Popen(
            [sys.executable, "-B", "-m", __spec__.name, folder, *networks_to_load],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as proc,
    ):
        for name in networks_to_load:
            if proc.stdout.readline().strip() != manifest["networks"][name]["sha256"]:
                proc.stdin.close()
                raise ValueError(f"Beklenmeyen ağ: {name}")
            items = np.load(Path(folder) / f"{name}.npy")
            tables.append((items, items / np.linalg.norm(items, axis=1, keepdims=True).clip(min=1e-12)))

        def recommend(selected, name=FINAL):
            if name not in rankers:
                raise ValueError(f"Bu oturumda {name} yüklü değil. Karşılaştırma için comparisons=True kullanın.")
            seeds = np.asarray([sorted(selected)], dtype=np.int64)
            if len(set(selected)) != 5 or len(selected) != 5 or seeds.min() < 0 or seeds.max() >= len(catalog.knn):
                raise ValueError("Model kapsamından beş farklı film seçin.")
            scores = catalog.knn[seeds[0]].sum(axis=0)
            scores[seeds[0]] = 0
            ids = aday.top(scores, havuz.K)[None, :]
            count = NETWORK_COUNT[name]
            networks = []
            if count:
                print(json.dumps([count, seeds[0].tolist()]), file=proc.stdin, flush=True)
                vectors = json.loads(proc.stdout.readline())
                for v, (items, unit) in zip(vectors, tables[:count], strict=True):
                    h = np.array([v], dtype=np.float32)
                    logits = h @ items.T
                    logits[0, seeds[0]] = -np.inf
                    top = havuz.topk(logits, havuz.K + havuz.EXTRA)
                    networks.append((h, items, top, logits.max(axis=1, keepdims=True), unit, logits))
                extra = havuz.extend(ids, networks[0][2], networks[-1][2])
                ids = np.column_stack([ids, extra])
            if ids.shape[1] < 10:
                raise ValueError("Katalogda yeterli aday yok.")
            names, x, parts = havuz.base_features(catalog, seeds, ids, True)
            for i, network in enumerate(networks):
                names.extend(havuz.NETWORKS[i] + "_" + key for key in kiyas.SUFFIX)
                features = havuz.network_features(seeds, ids, network[:4], unit=network[4], catalog_logits=network[5])
                x = np.concatenate([x, features], axis=2)
            rows = aday.Rows(names, ids, x, parts, None, None)
            _, plan = dogrula.rank(rankers[name], rows)
            return ids[0, plan[0]]

        try:
            yield recommend
        finally:
            proc.stdin.close()


def measure(base, models, work):
    picks = np.load(work / "outside_picks.npy")
    names = list(NETWORK_COUNT)
    timings = {key: [] for key in names}
    actual = {key: [] for key in names}
    with local_engine(base, models, comparisons=True) as recommend:
        for p in picks[:5]:
            for name in names:
                assert np.array_equal(recommend(p, name), recommend(p[::-1], name))
        for i, p in enumerate(picks):
            for key in names[i % 3 :] + names[: i % 3]:
                t = perf_counter_ns()
                ids = recommend(p, key)
                timings[key].append((perf_counter_ns() - t) / 1e6)
                actual[key].append(ids)
    out = {}
    truth = [set(t) for t in json.loads((work / "outside_truth.json").read_text())]
    for key, times in timings.items():
        expected = np.load(work / f"{key}_output.npy")
        identical = int((expected == actual[key]).all(axis=1).sum())
        hits = sum(not t.isdisjoint(ids) for t, ids in zip(truth, actual[key], strict=True))
        same_set = int((np.sort(expected, axis=1) == np.sort(actual[key], axis=1)).all(axis=1).sum())
        from deneyler.bes_film.deney import DISCOUNT

        labels = aday.labels(np.array(actual[key]), truth)
        ideal = np.cumsum(DISCOUNT)[np.minimum(10, [len(t) for t in truth]) - 1]
        ndcg = float(np.mean((labels @ DISCOUNT) / ideal))
        out[key] = dict(
            n=len(times),
            median_ms=float(np.median(times)),
            p95_ms=float(np.percentile(times, 95)),
            exact_lists=identical,
            hit_count=hits,
            same_sets=same_set,
            ndcg=ndcg,
        )
    return out


if __name__ == "__main__":
    worker()
