"""Film-film benzerlik bilesenleri ve "icerige dogru buzulen" hibrit benzerlik.

Uc yogun (n_film x n_film) bilesen bir kez hesaplanir, tum KNN ayarlari bunlardan turetilir:
  S_cf : davranis benzerligi  - kullanici ortalamasi cikarilmis (adjusted) ya da ham kosinus
  N    : ortak puanlayan kullanici sayisi n_ij
  S_g  : icerik benzerligi    - Tag Genome vektorlerinin (etiket ortalamasi cikarilmis) kosinusu

Hibrit benzerlik (bu projenin KNN'i):
  w_ij = n_ij / (n_ij + lambda)
  s_ij = w_ij * S_cf_ij + (1 - w_ij) * gamma * S_g_ij
Klasik shrinkage s = w * S_cf benzerligi az kanitta SIFIRA ceker; burada az kanitta ICERIGE ceker.
gamma = 0 klasik KNN'dir; n_ij = 0 olan (hic puani olmayan) filmde benzerlik saf icerik olur.

Olcek: Genome benzerlikleri yogun vektorlerden geldigi icin davranis benzerliklerinden ~7 kat buyuktur
(ML-25M'de tipik en iyi-100 komsu: S_cf ~0.08, S_g ~0.54). S_g bu orana gore olceklenir; boylece
gamma = 1 "icerik ve davranis ayni olcekte" demektir ve yorumlanabilir.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import scipy.sparse as sp
from sklearn.preprocessing import normalize

from filmrec.config import get_logger

log = get_logger("similarity")


@dataclass
class Components:
    S_cf: np.ndarray            # float32 (n x n)
    N: np.ndarray               # float32 (n x n) ortak puanlayan sayisi
    S_g: np.ndarray | None      # float32 (n x n) ya da None (genome yok); S_cf olcegine getirilmis
    has_genome: np.ndarray      # bool (n,)
    scale: float = 1.0          # S_g'ye uygulanan olcek (tipik S_cf / tipik S_g)

    @property
    def unrated(self) -> np.ndarray:
        """Egitimde hic puani olmayan filmler (N'nin kosegeni = filmi puanlayan kisi sayisi)."""
        return np.diag(self.N) == 0


def typical_top_similarity(S: np.ndarray, k: int = 100, chunk: int = 2048) -> float:
    """Her filmin en iyi k komsusu icindeki POZITIF benzerliklerin ortalamasinin medyani (kendisi haric).

    Yalnizca pozitifler sayilir, cunku komsu grafigi de yalnizca pozitif benzerlikleri kullanir; negatifler
    ortalamayi sifira cekip olcek oranini patlatabilir. Hic pozitif benzerlik yoksa 0 dondurur.
    """
    n = S.shape[0]
    k = min(k, n - 1)
    vals = []
    for s in range(0, n, chunk):
        B = S[s:s + chunk].copy()
        B[np.arange(B.shape[0]), np.arange(s, s + B.shape[0])] = -np.inf
        top = -np.partition(-B, k - 1, axis=1)[:, :k]
        pos = np.where(top > 0, top, 0.0)
        cnt = (top > 0).sum(axis=1)
        vals.append(np.divide(pos.sum(axis=1), cnt, out=np.full(len(cnt), np.nan), where=cnt > 0))
    v = np.concatenate(vals)
    v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) else 0.0


def user_means(R: sp.csr_matrix, lam: float = 5.0) -> np.ndarray:
    """Genel ortalamaya cekilmis kullanici ortalamasi: (toplam + lam*g) / (adet + lam)."""
    R = R.tocsr()
    g = float(R.data.mean()) if R.nnz else 3.5
    s = np.asarray(R.sum(axis=1)).ravel()
    n = np.diff(R.indptr)
    return ((s + lam * g) / (n + lam)).astype(np.float32)


def center_rows(R: sp.csr_matrix, means: np.ndarray) -> sp.csr_matrix:
    R = R.tocsr().astype(np.float32, copy=True)
    R.data -= np.repeat(means, np.diff(R.indptr))
    return R


def _gram_dense(Xn: sp.csr_matrix, chunk: int) -> np.ndarray:
    n = Xn.shape[0]
    XT = Xn.T.tocsr()
    out = np.empty((n, n), dtype=np.float32)
    for s in range(0, n, chunk):
        out[s:s + chunk] = (Xn[s:s + chunk] @ XT).toarray()
    return out


def genome_similarity(G: np.ndarray) -> np.ndarray:
    """Etiket ortalamasi cikarilmis Genome vektorlerinin kosinusu (ortak 'film olma' sinyali silinir)."""
    Gc = G - G.mean(axis=0, keepdims=True)
    Gn = Gc / np.maximum(np.linalg.norm(Gc, axis=1, keepdims=True), 1e-9)
    return (Gn @ Gn.T).astype(np.float32)


def compute_components(R: sp.csr_matrix, genome: np.ndarray | None, genome_items: np.ndarray | None,
                       metric: str = "adjusted", chunk: int = 1024) -> Components:
    """R: (kullanici x film) puan matrisi. genome: (m x etiket), genome_items: o satirlarin film indeksleri."""
    assert metric in {"adjusted", "cosine"}
    n_items = R.shape[1]
    X = center_rows(R, user_means(R)) if metric == "adjusted" else R.astype(np.float32)
    Xi = X.T.tocsr()                                   # film x kullanici
    log.info("S_cf (%s) hesaplaniyor: %d film", metric, n_items)
    S_cf = _gram_dense(normalize(Xi, axis=1).astype(np.float32).tocsr(), chunk)
    B = Xi.copy()
    B.data[:] = 1.0
    log.info("N (ortak puanlayan) hesaplaniyor")
    N = _gram_dense(B.astype(np.float32).tocsr(), chunk)

    has_g = np.zeros(n_items, dtype=bool)
    S_g = None
    if genome is not None:
        full = np.zeros((n_items, genome.shape[1]), dtype=np.float32)
        full[genome_items] = genome
        has_g[genome_items] = True
        log.info("S_g (Tag Genome) hesaplaniyor")
        S_g = genome_similarity(full)
        S_g[~has_g] = 0.0
        S_g[:, ~has_g] = 0.0
        t_cf, t_g = typical_top_similarity(S_cf), typical_top_similarity(S_g)
        if t_cf > 0 and t_g > 0:
            scale = t_cf / t_g
        else:
            log.warning("Olcek hesaplanamadi (tipik S_cf=%.3g, S_g=%.3g); olcek=1 kullaniliyor", t_cf, t_g)
            scale = 1.0
        S_g *= scale
        log.info("S_g olcegi: %.3f", scale)
        return Components(S_cf=S_cf, N=N, S_g=S_g, has_genome=has_g, scale=scale)
    return Components(S_cf=S_cf, N=N, S_g=S_g, has_genome=has_g)


def blend_rows(c: Components, rows: slice, shrink: float, gamma: float,
               gamma_cold: float | None = None, unrated: np.ndarray | None = None) -> np.ndarray:
    """Hibrit benzerligin bir satir parcasi (yogun).

    gamma_cold: iki filmden biri hic puanlanmamissa (yeni film) kullanilan gamma. None ise gamma.
    Iki film de puanliysa formul degismez; yani sicak filmlerin komsuluklari etkilenmez.
    """
    n = c.N[rows]
    w = n / (n + shrink) if shrink > 0 else (n > 0).astype(np.float32)
    s = w * c.S_cf[rows]
    if c.S_g is None:
        return s
    if gamma_cold is None or unrated is None or not unrated.any():
        return s + (1.0 - w) * gamma * c.S_g[rows] if gamma > 0 else s
    g = np.full(n.shape, gamma, dtype=np.float32)
    g[unrated[rows]] = gamma_cold
    g[:, unrated] = gamma_cold
    return s + (1.0 - w) * g * c.S_g[rows]


def neighbor_graph(c: Components, k: int, shrink: float, gamma: float, chunk: int = 1024,
                   content_only: bool = False, gamma_cold: float | None = None) -> sp.csr_matrix:
    """Her film icin en benzer k film (yalnizca pozitif benzerlik, kendisi haric) -> seyrek (n x n)."""
    n = c.N.shape[0]
    k = min(k, n - 1)
    unrated = c.unrated if gamma_cold is not None else None
    rows_, cols_, vals_ = [], [], []
    for s in range(0, n, chunk):
        e = min(s + chunk, n)
        if content_only:
            B = c.S_g[s:e].copy() if c.S_g is not None else np.zeros((e - s, n), np.float32)
        else:
            B = blend_rows(c, slice(s, e), shrink, gamma, gamma_cold, unrated)
        B[np.arange(e - s), np.arange(s, e)] = -np.inf
        idx = np.argpartition(-B, k - 1, axis=1)[:, :k]
        val = np.take_along_axis(B, idx, axis=1)
        keep = val > 0
        rows_.append(np.repeat(np.arange(s, e), k).reshape(-1, k)[keep])
        cols_.append(idx[keep])
        vals_.append(val[keep])
    return sp.csr_matrix((np.concatenate(vals_), (np.concatenate(rows_), np.concatenate(cols_))),
                         shape=(n, n), dtype=np.float32)
