"""TMDB metninden Tag Genome tahmini: Genome'u olmayan filmler (2020-2026) icin icerik vektoru.

Eski filmlerde hem Genome hem TMDB metni (anahtar kelime, tur, yonetmen, oyuncu, dil, onyil, ozet) var;
bu filmlerden "metin -> Genome" ogrenilir ve yeni filmlere uygulanir.

Yontemler:
  ridge    : TF-IDF -> Genome'un 128 boyutlu PCA ozeti (Ridge regresyon) -> 1.128 etikete geri acilir
  knn      : metince en benzer k eski filmin Genome'larinin agirlikli ortalamasi (agirlik = benzerlik^p)
  ensemble : ikisinin ortalamasi

ML-25M dogrulamasi (658 saklanmis film, "yeni filmler rafi" NDCG@10):
  Genome yok 0,008 | metin-KNN 0,061 | Ridge 0,067 | ortalama 0,070 | gercek Genome 0,112
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.decomposition import PCA
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.preprocessing import normalize


def _slug(s) -> str:
    return re.sub(r"[^0-9a-z]+", "", str(s).lower())


def _tokens(prefix: str, xs, limit: int | None = None) -> str:
    xs = [] if xs is None or (isinstance(xs, float) and np.isnan(xs)) else list(xs)
    return " ".join(f"{prefix}_{_slug(x)}" for x in xs[:limit] if _slug(x))


def text_features(films: pd.DataFrame, weights: tuple[float, float, float] = (1.0, 0.8, 0.7)) -> sp.csr_matrix:
    """(film x ozellik) L2-normalize TF-IDF. Satir sirasi films ile aynidir.

    Bloklar: [anahtar kelimeler] [tur + yonetmen + ilk 5 oyuncu + dil + onyil] [Ingilizce ozet]
    """
    kw = films["keywords"].map(lambda x: _tokens("kw", x))
    meta = (films["genres_tmdb"].map(lambda x: _tokens("g", x)) + " "
            + films["directors"].map(lambda x: _tokens("dir", x)) + " "
            + films["cast"].map(lambda x: _tokens("cast", x, 5)) + " "
            + films["original_language"].fillna("").map(lambda x: f"lang_{x}" if x else "") + " "
            + films["year"].map(lambda y: "" if pd.isna(y) else f"dec_{int(y) // 10 * 10}"))
    ov = films["overview_en"].fillna("")
    specs = [(kw, dict(token_pattern=r"\S+", min_df=2, sublinear_tf=True)),
             (meta, dict(token_pattern=r"\S+", min_df=2, sublinear_tf=True)),
             (ov, dict(stop_words="english", min_df=3, max_features=30000, sublinear_tf=True))]
    blocks = []
    for (docs, kwargs), w in zip(specs, weights, strict=True):
        if docs.str.strip().ne("").sum() >= 3:
            blocks.append(w * normalize(TfidfVectorizer(**kwargs).fit_transform(docs)))
    return normalize(sp.hstack(blocks).tocsr().astype(np.float32))


class GenomePredictor:
    def __init__(self, method: str = "ensemble", ridge_alpha: float = 1.0, pca_components: int = 128,
                 knn_k: int = 50, knn_power: float = 2.0, seed: int = 42):
        assert method in {"ridge", "knn", "ensemble"}
        self.method, self.ridge_alpha, self.pca_components = method, ridge_alpha, pca_components
        self.knn_k, self.knn_power, self.seed = knn_k, knn_power, seed

    def fit(self, X: sp.csr_matrix, G: np.ndarray):
        self.X_, self.G_ = X.tocsr(), G.astype(np.float32)
        if self.method in {"ridge", "ensemble"}:
            n_comp = min(self.pca_components, G.shape[0] - 1, G.shape[1])
            self.pca_ = PCA(n_comp, random_state=self.seed).fit(self.G_)
            self.ridge_ = Ridge(alpha=self.ridge_alpha).fit(self.X_, self.pca_.transform(self.G_))
        return self

    def _ridge(self, X) -> np.ndarray:
        z = self.ridge_.predict(X)
        if z.ndim == 1:                       # tek PCA bileseni: Ridge 1 boyutlu dondurur
            z = z[:, None]
        return self.pca_.inverse_transform(z).clip(0, 1)

    def _knn(self, X, chunk: int = 2048) -> np.ndarray:
        out = np.empty((X.shape[0], self.G_.shape[1]), dtype=np.float32)
        k = min(self.knn_k, self.X_.shape[0] - 1)
        for s in range(0, X.shape[0], chunk):
            S = (X[s:s + chunk] @ self.X_.T).toarray()
            idx = np.argpartition(-S, k - 1, axis=1)[:, :k]
            w = np.take_along_axis(S, idx, axis=1).clip(0) ** self.knn_power + 1e-9
            out[s:s + chunk] = (w[:, :, None] * self.G_[idx]).sum(1) / w.sum(1, keepdims=True)
        return out

    def predict(self, X: sp.csr_matrix) -> np.ndarray:
        X = X.tocsr()
        if self.method == "ridge":
            return self._ridge(X).astype(np.float32)
        if self.method == "knn":
            return self._knn(X)
        return ((self._ridge(X) + self._knn(X)) / 2).astype(np.float32)


def evaluate_prediction(P: np.ndarray, G_true: np.ndarray, G_ref: np.ndarray, k: int = 50) -> dict:
    """Tahmin kalitesi: (1) ortalamasi cikarilmis kosinus, (2) referans filmler arasinda en benzer k icerik
    komsusunun gercek Genome ile bulunanlarla ortusmesi."""
    mu = G_ref.mean(axis=0)
    a, b = normalize(P - mu), normalize(G_true - mu)
    ref = normalize(G_ref - mu)
    k = min(k, ref.shape[0] - 1)
    St, Sp = b @ ref.T, a @ ref.T
    tt = np.argpartition(-St, k - 1, axis=1)[:, :k]
    pp = np.argpartition(-Sp, k - 1, axis=1)[:, :k]
    overlap = float(np.mean([len(set(x) & set(y)) / k for x, y in zip(tt, pp, strict=True)]))
    return {"cosine": float((a * b).sum(axis=1).mean()), f"neighbor_overlap@{k}": overlap}
