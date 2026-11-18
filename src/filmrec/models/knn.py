"""KNN modelleri. Ortak arayuz:
    model.fit(R)                     R: (kullanici x film) csr puan matrisi
    model.score(R_rows, self_idx)    -> (b x n_film) siralama skoru (yuksek = once)

Item-KNN skoru (siralama icin):  skor(u,i) = sum_j s_ij (r_uj - mu_u) * exp(-yas_uj / tau)
  j: i'nin komsulari arasindan u'nun puanladiklari. Paydada normalizasyon yoktur; normalizasyon
  az komsulu nadir filmleri yukari tasir ve ilk-N listesini bozar (ilk prototipte olculdu).
  yas_uj: puanin, kullanicinin son puanindan kac gun once verildigi. tau=None ise agirlik yok.
  (ML-25M dogrulama: tau=365 gun NDCG@10'u %2,8 artirdi; satir normalizasyonu ise %27 dusurdu.)
Item-KNN puan tahmini (RMSE icin):  r(u,i) = mu_i + sum_j s_ij (r_uj - mu_j) / (sum_j |s_ij| + delta)
"""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
from sklearn.preprocessing import normalize

from filmrec.models.similarity import Components, center_rows, neighbor_graph, user_means


class Popularity:
    name = "Populerlik"

    def fit(self, R: sp.csr_matrix):
        self.count_ = np.asarray((R != 0).sum(axis=0)).ravel().astype(np.float32)
        return self

    def score(self, R_rows: sp.csr_matrix, self_idx=None) -> np.ndarray:
        return np.tile(self.count_, (R_rows.shape[0], 1))


class ItemKNN:
    """Film bazli KNN. Benzerlik grafigi disaridan (Components) uretilir; boylece ayni bilesenlerle
    davranis (gamma=0), saf icerik (content_only) ve hibrit modeller kurulur."""

    def __init__(self, components: Components, k: int = 100, shrink: float = 100.0, gamma: float = 0.0,
                 tau: float | None = None, content_only: bool = False, name: str | None = None,
                 gamma_cold: float | None = None):
        self.c, self.k, self.shrink, self.gamma, self.tau = components, k, shrink, gamma, tau
        self.content_only, self.gamma_cold = content_only, gamma_cold
        kind = "Icerik-KNN" if content_only else ("Hibrit-KNN" if gamma > 0 else "Item-KNN")
        self.name = name or f"{kind}(k={k},lambda={shrink},gamma={gamma},tau={tau})"

    def fit(self, R: sp.csr_matrix, ts: sp.csr_matrix | None = None):
        """ts: R ile ayni seyreklik yapisinda zaman damgalari (saniye); yakinlik agirligi icin."""
        R = R.tocsr()
        self.global_mean_ = float(R.data.mean())
        self.item_mean_ = self._item_means(R)
        self.S_ = neighbor_graph(self.c, self.k, self.shrink, self.gamma, content_only=self.content_only,
                                 gamma_cold=self.gamma_cold)
        self.S_abs_ = abs(self.S_).tocsr()
        self.age_ = None
        if ts is not None:
            ts = ts.tocsr().astype(np.float64)
            nonempty = np.diff(ts.indptr) > 0
            last = np.zeros(ts.shape[0])
            if ts.nnz:                                  # bos satirlar reduceat'i bozar: yalnizca dolu satirlar
                last[nonempty] = np.maximum.reduceat(ts.data, ts.indptr[:-1][nonempty])
            age = ts.copy()
            age.data = ((np.repeat(last, np.diff(ts.indptr)) - ts.data) / 86400.0).astype(np.float32)
            self.age_ = age
        return self

    def _item_means(self, R: sp.csr_matrix, lam: float = 5.0) -> np.ndarray:
        s = np.asarray(R.sum(axis=0)).ravel()
        n = np.asarray((R != 0).sum(axis=0)).ravel()
        return ((s + lam * self.global_mean_) / (n + lam)).astype(np.float32)

    def score(self, R_rows: sp.csr_matrix, self_idx=None) -> np.ndarray:
        """self_idx verilirse (egitimdeki kullanicilar) ve tau tanimliysa eski puanlarin agirligi azaltilir.
        Yeni (egitimde olmayan) kullanicilarda zaman bilgisi yoktur; agirlik uygulanmaz."""
        R_rows = R_rows.tocsr()
        D = center_rows(R_rows, user_means(R_rows))
        if self.age_ is not None and self.tau and self_idx is not None:
            W = self.age_[np.asarray(self_idx)].tocsr()
            W.data = np.exp(-W.data / self.tau).astype(np.float32)
            D = D.multiply(W).tocsr()
        return (D @ self.S_.T).toarray()

    def predict(self, R_rows: sp.csr_matrix, delta: float = 1.0) -> np.ndarray:
        """Puan tahmini (0.5-5)."""
        R_rows = R_rows.tocsr().astype(np.float32, copy=True)
        D = R_rows.copy()
        D.data -= self.item_mean_[D.indices]
        M = R_rows.copy()
        M.data[:] = 1.0
        num = (D @ self.S_.T).toarray()
        den = (M @ self.S_abs_.T).toarray()
        return np.clip(self.item_mean_[None, :] + num / (den + delta), 0.5, 5.0)


class UserKNN:
    """Kullanici bazli KNN. 162 bin kullanicinin hepsiyle benzerlik pahali oldugu icin komsular rastgele
    bir kullanici havuzundan (pool) secilir; degerlendirilen kullanicinin kendisi haric tutulur."""

    def __init__(self, k: int = 100, shrink: float = 10.0, pool: int = 30000, seed: int = 42, chunk: int = 500):
        self.k, self.shrink, self.pool, self.seed, self.chunk = k, shrink, pool, seed, chunk
        self.name = f"User-KNN(k={k},havuz={pool})"

    def fit(self, R: sp.csr_matrix):
        R = R.tocsr()
        rng = np.random.default_rng(self.seed)
        self.pool_idx_ = np.sort(rng.choice(R.shape[0], size=min(self.pool, R.shape[0]), replace=False))
        P = R[self.pool_idx_]
        self.Dp_ = center_rows(P, user_means(P))
        self.Pn_ = normalize(self.Dp_, axis=1).astype(np.float32).tocsr()
        Bp = P.copy()
        Bp.data[:] = 1.0
        self.BpT_ = Bp.T.tocsr().astype(np.float32)
        return self

    def score(self, R_rows: sp.csr_matrix, self_idx=None) -> np.ndarray:
        R_rows = R_rows.tocsr()
        out = np.empty((R_rows.shape[0], self.Dp_.shape[1]), dtype=np.float32)
        for s in range(0, R_rows.shape[0], self.chunk):
            e = min(s + self.chunk, R_rows.shape[0])
            Rb = R_rows[s:e]
            Xn = normalize(center_rows(Rb, user_means(Rb)), axis=1).astype(np.float32)
            S = (Xn @ self.Pn_.T).toarray()
            if self.shrink > 0:
                B = Rb.copy()
                B.data[:] = 1.0
                co = (B.astype(np.float32) @ self.BpT_).toarray()
                S *= co / (co + self.shrink)
            if self_idx is not None:
                pos = np.searchsorted(self.pool_idx_, np.asarray(self_idx)[s:e])
                hit = (pos < len(self.pool_idx_)) & (self.pool_idx_[np.minimum(pos, len(self.pool_idx_) - 1)]
                                                   == np.asarray(self_idx)[s:e])
                S[np.arange(e - s)[hit], pos[hit]] = -np.inf
            k = min(self.k, S.shape[1] - 1)
            idx = np.argpartition(-S, k - 1, axis=1)[:, :k]
            val = np.take_along_axis(S, idx, axis=1)
            val[val < 0] = 0.0
            W = sp.csr_matrix((val.ravel(), (np.repeat(np.arange(e - s), k), idx.ravel())),
                              shape=(e - s, S.shape[1]))
            out[s:e] = (W @ self.Dp_).toarray()
        return out
