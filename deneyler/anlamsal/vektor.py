"""Sabit MiniLM ağırlıklarıyla İngilizce özetleri yerelde kodla."""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
from sklearn.preprocessing import normalize

from filmrec.config import CACHE, INTERIM, PROCESSED

DIRECTORY = CACHE / "anlamsal"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
DIGESTS = {
    "model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
}
MAX_LENGTH = 256


def catalog():
    size = len(pd.read_parquet(INTERIM / "items_ml.parquet", columns=["item"]))
    films = pd.read_parquet(PROCESSED / "films.parquet", columns=["item", "overview_en", "title_en"])
    films = films.set_index("item")
    if not films.index.is_unique:
        raise ValueError("Film kimlikleri tekrarlanıyor.")
    films = films.loc[np.arange(size)]
    return films.overview_en.fillna("").str.strip().tolist(), films.title_en


def cache_path(texts):
    payload = json.dumps([REVISION, MAX_LENGTH, texts], ensure_ascii=False).encode()
    return DIRECTORY / f"{hashlib.sha256(payload).hexdigest()}.npy"


def pool(states, mask):
    """Dolgu konumlarını dışarıda tutarak ortalama al ve birim uzunluğa getir."""
    weights = mask[:, :, None].astype(np.float32)
    return normalize((states * weights).sum(axis=1) / weights.sum(axis=1).clip(min=1))


def encode(texts):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    for name, digest in DIGESTS.items():
        if hashlib.sha256((DIRECTORY / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Beklenmeyen model dosyası: {name}")
    tokenizer = Tokenizer.from_file(str(DIRECTORY / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=MAX_LENGTH)
    tokenizer.enable_padding()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    session = ort.InferenceSession(str(DIRECTORY / "model.onnx"), options, providers=["CPUExecutionProvider"])
    output = np.zeros((len(texts), 384), dtype=np.float32)
    order = sorted((i for i, text in enumerate(texts) if text), key=lambda i: len(texts[i]))
    for start in range(0, len(order), 32):
        ids = order[start:start + 32]
        tokens = tokenizer.encode_batch([texts[i] for i in ids])
        mask = np.asarray([t.attention_mask for t in tokens], dtype=np.int64)
        inputs = {"input_ids": np.asarray([t.ids for t in tokens], dtype=np.int64),
                  "attention_mask": mask, "token_type_ids": np.zeros_like(mask)}
        output[ids] = pool(session.run(None, inputs)[0], mask)
        if start % 2048 == 0:
            print(start, "/", len(order), flush=True)
    return output


def centered(raw, texts):
    valid = np.array([bool(text) for text in texts])
    if raw.shape != (len(texts), 384) or not np.isfinite(raw).all():
        raise ValueError("Vektör dosyasının boyutu veya değerleri geçersiz.")
    if not np.allclose(np.linalg.norm(raw, axis=1), valid.astype(float), atol=1e-5):
        raise ValueError("Vektörler katalogdaki özetlerle eşleşmiyor.")
    x = np.zeros_like(raw)
    x[valid] = normalize(raw[valid] - raw[valid].mean(axis=0))
    return x


if __name__ == "__main__":
    summaries, _ = catalog()
    vectors = encode(summaries)
    centered(vectors, summaries)
    np.save(cache_path(summaries), vectors)
    print(cache_path(summaries))
