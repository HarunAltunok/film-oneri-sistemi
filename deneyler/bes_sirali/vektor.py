"""Perde'nin sırasız beş seçimini iki donmuş modele uygula. LightGBM ayrı süreçte çalışır."""

import argparse
import hashlib
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

SOURCE = Path(__file__).resolve().parents[1] / "sinir_agi"
sys.path.insert(0, str(SOURCE))
from sasrec import SASRec  # noqa: E402

PERM = torch.tensor(list(itertools.permutations(range(5))), dtype=torch.long)


def load(name):
    if name == "sasrec":
        model_class = SASRec
    elif name == "hstu":
        from hstu import HSTU

        model_class = HSTU
    else:
        raise ValueError(f"Bilinmeyen model: {name}")
    path = SOURCE / "sonuclar" / name / "model.pt"
    ck = torch.load(path, map_location="cpu", weights_only=True)
    meta = json.loads(path.with_name("metrics.json").read_text())
    assert ck["n_film"] == 13172 and meta["ayarlar"]["alt_kume"] == 0
    assert all(meta["ayarlar"][k] == v for k, v in ck["ayar"].items())
    net = model_class(ck["n_film"], **ck["ayar"]).eval()
    net.load_state_dict(ck["agirliklar"], strict=True)
    assert all(torch.isfinite(w).all() for w in net.parameters())
    return net, hashlib.sha256(path.read_bytes()).hexdigest()


def compact(model, x):
    # Soldaki boşluklar maskeli. SASRec'te gerçek konumlar 195..199, HSTU göreli konum kullanır.
    if isinstance(model, SASRec):
        h = model.film_emb(x) * model.boyut**0.5 + model.konum_emb.weight[-5:]
        mask = torch.ones(5, 5, dtype=torch.bool, device=x.device).triu(1)
        return model.son_norm(model.bloklar(h, mask=mask)[:, -1])
    return model(x, torch.zeros_like(x))[:, -1]


def encode(model, picks):
    canon = torch.sort(picks.long(), dim=1).values
    if canon.shape[1] != 5 or (canon[:, 1:] == canon[:, :-1]).any() or canon.min() < 0:
        raise ValueError("Beş farklı film gerekli.")
    x = (canon[:, PERM.to(canon.device)] + 1).reshape(-1, 5)
    # Son skor doğrusal. 120 ayrı katalog çarpımı yerine gizli durumların ortalamasını kullan.
    return compact(model, x).reshape(len(picks), 120, -1).mean(1)


def verify(model, picks):
    x = (picks[0, PERM] + 1).long()
    full = torch.nn.functional.pad(x, (195, 0))
    ref = model(full, torch.zeros_like(full))[:, -1]
    short = compact(model, x)
    torch.testing.assert_close(short, ref, atol=2e-5, rtol=2e-5)
    avg = encode(model, picks[:1])
    torch.testing.assert_close(avg, encode(model, picks[:1].flip(1)), atol=0, rtol=0)
    w = model.film_vektorleri().T
    torch.testing.assert_close(avg[0] @ w, (ref @ w).mean(0), atol=3e-5, rtol=2e-5)
    return float((short - ref).abs().max())


@torch.inference_mode()
def run(work, parts, batch=24):
    for name in ("sasrec", "hstu"):
        model, digest = load(name)
        for part in parts:
            picks = torch.from_numpy(np.load(work / f"{part}_picks.npy")).long()
            start = time.monotonic()
            diff = verify(model, picks)
            out = []
            for j, selected in enumerate(picks.split(batch)):
                out.append(encode(model, selected))
                if j % 200 == 0:
                    print(
                        name,
                        part,
                        j * batch + len(selected),
                        "/",
                        len(picks),
                        round(time.monotonic() - start, 2),
                        flush=True,
                    )
            h = torch.cat(out)
            assert torch.isfinite(h).all()
            np.savez(
                work / f"{part}_{name}.npz",
                h=h.numpy(),
                items=model.film_vektorleri().numpy(),
                picks=picks.numpy(),
                sha256=digest,
                max_error=diff,
            )
            print(name, part, len(h), round(time.monotonic() - start, 2), diff, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("parts", nargs="+")
    args = parser.parse_args()
    torch.set_num_threads(5)
    run(args.work, args.parts)
