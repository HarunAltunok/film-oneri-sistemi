"""Yerel filmrec paketinden bağımsız, tek HTML prototipi üretir."""

import argparse
import base64
import gzip
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--models", type=Path, default=Path("models"))
parser.add_argument("--work", type=Path, required=True)
parser.add_argument("--ranker", type=Path, required=True)
parser.add_argument("--out", type=Path, default=Path("Perde.html"))
args = parser.parse_args()


def packed(raw):
    return base64.b64encode(gzip.compress(raw, compresslevel=5, mtime=0)).decode()


def clean(x):
    return "" if pd.isna(x) else str(x)


def tree(node):
    if "leaf_value" in node:
        return node["leaf_value"]
    assert node["decision_type"] == "<=" and node["missing_type"] in ("None", "NaN")
    missing_left = node["default_left"] if node["missing_type"] == "NaN" else 0 <= node["threshold"]
    return [node["split_feature"], node["threshold"], missing_left, tree(node["left_child"]), tree(node["right_child"])]


def export(work, films):
    from scipy import sparse
    import lightgbm as lgb
    from deneyler.lambdarank import aday
    from deneyler.bes_sirali import kiyas
    from filmrec.config import PROCESSED

    hashes = json.loads((work / "secim.json").read_text())["hashes"]
    for filename in ("knn.npz", "light.npy", "pop.npz", "stats.json"):
        if kiyas.sha(work / filename) != hashes[filename]:
            raise ValueError(f"Katalog değişmiş: {filename}")
    manifest = json.loads((HERE.parent / "deneyler/bes_sirali/sonuclar.json").read_text())
    if kiyas.sha(args.ranker) != manifest["exploration"]["train"]["sasrec"]["sha256"]:
        raise ValueError("50+20 sıralayıcısı bekleniyor.")
    model = lgb.Booster(model_file=str(args.ranker))
    c = aday.Catalog(work)
    nb = sparse.load_npz(work / "knn.npz").tocsc()
    nb.sort_indices()
    assert (nb.data > 0).all() and nb.has_canonical_format
    n = len(c.knn)
    source = pd.read_parquet(PROCESSED / "films.parquet", columns=["item", "movieId"]).sort_values("item")
    assert np.array_equal(source.movieId.to_numpy()[:n], films.movieId.to_numpy()[:n])
    assert c.genres.shape[1] < 31
    genres = c.genres.astype(np.int32) @ (1 << np.arange(c.genres.shape[1]))
    metadata = [
        [
            int(c.counts[i]),
            float(c.mean[i]),
            float(c.like_rate[i]),
            int(c.year[i]) if np.isfinite(c.year[i]) else None,
            int(c.language[i]),
            [int(v) for v in c.directors[i] if v >= 0],
            int(genres[i]),
        ]
        for i in range(n)
    ]
    trees = [tree(node["tree_structure"]) for node in model.dump_model()["tree_info"]]
    spec = dict(trees=trees, names=model.feature_name(), meta=metadata, keys=["genome", "ozet", "gcn"])
    extra = [packed(json.dumps(spec, separators=(",", ":"), allow_nan=False).encode())]
    for a in (nb.indptr.astype("<u4"), nb.indices.astype("<u2"), nb.data.astype("<f4")):
        extra.append(packed(a.tobytes()))
    # Genome değerleri 1/4000 adımlarında. Merkezleme ve norm verisini koru.
    from sklearn.utils.extmath import row_norms

    with np.load(PROCESSED / "genome.npz") as archive:
        raw, idx = archive["matrix"], archive["item"]
    codes = np.zeros(c.genome.shape, dtype="<u2")
    codes[idx] = np.rint(raw * 4000).astype(np.uint16)
    assert np.array_equal(codes[idx].astype(np.float32) / 4000, raw)
    center = raw.mean(axis=0)
    norms = np.zeros(n, dtype="<f4")
    norms[idx] = row_norms(raw - center)
    assert np.array_equal((raw - center) / norms[idx, None], c.genome[idx])
    extra.append(packed(codes.view(np.uint8).reshape(-1, 2).T.tobytes()))
    for a in (center, norms, c.text, c.light):
        extra.append(packed(a.astype("<f4").tobytes()))
    extra.append(packed(subprocess.check_output([sys.executable, "-B", "-m", "perde.weights"])))
    # Tahminleri ana sıralayıcıdan ayrı tut. Kapsam dışı filmler için sadece kendi satırlarını ekle.
    with np.load(PROCESSED / "genome_pred.npz") as pred:
        order = np.argsort(pred["item"])
        order = order[pred["item"][order] >= n]
        assert np.array_equal(pred["item"][order], np.arange(n, len(films)))
        recent = pred["matrix"][order] - center
    recent /= row_norms(recent)[:, None].clip(min=1e-12)
    assert np.isfinite(recent).all()
    extra.append(packed(recent.astype("<f4").tobytes()))
    return extra


def bake():
    f = pd.read_parquet(args.models / "items.parquet").sort_values("item")
    assert np.array_equal(f.item, np.arange(len(f))) and len(f) < 65536
    expected = {11239: "Interstellar", 12453: "La La Land", 14099: "Dune: Part Two"}
    if any(f.iloc[i].title_en != title for i, title in expected.items()):
        raise ValueError("Film dizinleri değişmiş. Önce perde.js içindeki sahne ve vitrin listelerini güncelleyin.")
    movies = []
    for m in f.itertuples():
        title = clean(m.title_tr) or clean(m.title_en) or clean(m.title)
        orig = clean(m.title_en) or clean(m.title)
        movies.append(
            [
                title,
                orig if orig != title else "",
                int(m.year) if pd.notna(m.year) else 0,
                list(m.genres),
                clean(m.poster_path),
                clean(m.backdrop_path),
                int(m.runtime) if pd.notna(m.runtime) else 0,
                list(m.directors)[:2],
                clean(m.overview_tr) or clean(m.overview_en),
                int(m.n_ratings or 0),
                int(m.vote_count) if pd.notna(m.vote_count) else 0,
                clean(m.title),
            ]
        )
    data = packed(json.dumps(movies, ensure_ascii=False, separators=(",", ":")).encode())
    edges = pd.read_parquet(args.models / "neighbors.parquet").sort_values(["neighbor", "item"])
    assert (edges.sim > 0).all() and np.isfinite(edges.sim).all()
    assert edges[["item", "neighbor"]].min().min() >= 0 and edges[["item", "neighbor"]].max().max() < len(f)
    assert not edges.duplicated(["item", "neighbor"]).any()
    group = np.bincount(edges.neighbor, minlength=len(f))
    offsets = np.r_[0, np.cumsum(group)].astype("<u4")
    arrays = [
        offsets,
        edges.item.to_numpy(dtype="<u2"),
        edges.sim.to_numpy(dtype="<f4"),
    ]
    blob = [packed(a.tobytes()) for a in arrays]
    return json.dumps([data, *blob, *export(args.work, f)], separators=(",", ":"))


if __name__ == "__main__":
    html = (HERE / "page.html").read_text(encoding="utf-8")
    for name in ("style.css", "perde.js", "rank.js", "sasrec.js", "pilot.js", "fonts.css"):
        html = html.replace(
            "@@" + name + "@@",
            ((HERE.parent / "site/perde" if name == "fonts.css" else HERE) / name).read_text(encoding="utf-8"),
        )
    for name in ("acilis", "afis"):
        jpg = (HERE.parent / "site" / "perde" / f"{name}.jpg").read_bytes()
        html = html.replace(f"@@{name}@@", "data:image/jpeg;base64," + base64.b64encode(jpg).decode())
    notices = [(HERE.parent / "site/perde" / f"{font}-OFL.txt").read_text() for font in ("DM-Sans", "Instrument-Serif")]
    html = html.replace("</head>", "<!--\n" + "\n".join(notices) + "\n--></head>")
    args.out.write_text(html.replace("@@data@@", bake()), encoding="utf-8")
    print(args.out, args.out.stat().st_size)
