"""SASRec ağırlıklarını ayrı süreçte tarayıcının okuyacağı sırayla yaz."""

import json
import sys
from pathlib import Path

from deneyler.bes_sirali.vektor import load


def export():
    net, digest = load("sasrec")
    manifest = Path(__file__).resolve().parents[1] / "deneyler/bes_sirali/sonuclar.json"
    if digest != json.loads(manifest.read_text())["networks"]["sasrec"]["sha256"]:
        raise ValueError("SASRec ağırlıkları değişmiş.")
    weights = [net.film_emb.weight[1:], net.konum_emb.weight[-5:]]
    for layer in net.bloklar.layers:
        assert layer.self_attn.num_heads == 2 and layer.norm_first
        weights.extend([layer.self_attn.in_proj_weight, layer.self_attn.in_proj_bias])
        for module in (layer.self_attn.out_proj, layer.linear1, layer.linear2, layer.norm1, layer.norm2):
            weights.extend([module.weight, module.bias])
    weights.extend([net.son_norm.weight, net.son_norm.bias])
    for tensor in weights:
        sys.stdout.buffer.write(tensor.detach().numpy().astype("<f4").tobytes())


if __name__ == "__main__":
    export()
