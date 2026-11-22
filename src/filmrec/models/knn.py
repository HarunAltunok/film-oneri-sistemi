"""KNN modelleri: benzerlik tablosundan bir kullaniciya oneri listesi cikarmak.

KNN = K-Nearest Neighbors (K en yakin komsu): bir karar verirken ona en cok benzeyen K ornege bak.
Bu dosyada uc model var; hepsinin ortak arayuzu:
    model.fit(R)                    R: (kullanici x film) puan matrisi -> modeli hazirla
    model.score(R_rows, self_idx)   -> (kullanici x film) skor tablosu; skoru yuksek film listede ustte

  Popularity : herkese en cok puanlanan filmleri onerir (taban cizgisi: "KNN bundan iyi mi?")
  ItemKNN    : ANA MODEL. "Sevdigin filmlere benzeyen filmler." Komsular = filmler.
  UserKNN    : karsilastirma icin. "Sana benzeyen kisilerin sevdigi filmler." Komsular = kullanicilar.

Item-KNN skoru:
    skor(u, i) = SUM_j  s_ij * (r_uj - mu_u) * exp(-yas_uj / tau)
      j        : i'nin en yakin k komsusu arasindan u'nun puanladiklari
      s_ij     : i ile j'nin benzerligi (similarity.py)        -> oyun AGIRLIGI
      r_uj-mu_u: u, j'yi kendi ortalamasina gore ne kadar sevdi -> oyun YONU (+ sevdi, - sevmedi)
      exp(...) : puan ne kadar eski? (tazelik, tau gun)        -> eski zevkin etkisi azalir
    Sezgi: kullanicinin puanladigi her film, kendi komsularina "oy" verir; oylar toplanir.

Neden paydada normalizasyon yok? Ders kitabi formulu toplami sum_j |s_ij| ile boler (agirlikli ortalama).
Bu, tek bir filme hafifce benzeyen nadir filmleri cok filmden destek alanlarla esitleyip ilk-10 listesini bozar;
projede olculdu: siralama basarisi yariya dustu. Biz siralama yapiyoruz, puan tahmini degil.
(ML-25M dogrulama: tau=365 gun NDCG@10'u %2,8 artirdi; satir normalizasyonu ise %27 dusurdu.)
"""
from __future__ import annotations
import numpy as np
import scipy.sparse as sp
from sklearn.preprocessing import normalize
from filmrec.models.similarity import Components, center_rows, neighbor_graph, user_means


class Popularity:
    """Taban cizgisi: herkese ayni listeyi, en cok puanlanan filmleri onerir. Kisisellestirme yok."""
    name = "Populerlik"

    def fit(self, R: sp.csr_matrix):
        # (R != 0).sum(axis=0): her sutunda (filmde) kac dolu hucre var = filmi kac kisi puanlamis
        self.count_ = np.asarray((R != 0).sum(axis=0)).ravel().astype(np.float32)
        return self

    def score(self, R_rows: sp.csr_matrix, self_idx=None) -> np.ndarray:
        # Her kullaniciya ayni skor satiri (np.tile: satiri kullanici sayisi kadar alt alta kopyala)
        return np.tile(self.count_, (R_rows.shape[0], 1))


class ItemKNN:
    """Film bazli KNN (ana model). Benzerlik tablolari (Components) disaridan verilir; boylece ayni tablolarla
    davranis (gamma=0, "klasik"), saf icerik (content_only) ve hibrit (gamma>0) modeller kurulur."""

    def __init__(self, components: Components, k: int = 100, shrink: float = 100.0, gamma: float = 0.0,
                 tau: float | None = None, content_only: bool = False, name: str | None = None,
                 gamma_cold: float | None = None):
        # k: film basina tutulan komsu sayisi | shrink: lambda (guven agirligi) | gamma: icerik agirligi
        # tau: tazelik (gun), None = yok | content_only: yalnizca Genome benzerligi | gamma_cold: deney ayari
        self.c, self.k, self.shrink, self.gamma, self.tau = components, k, shrink, gamma, tau
        self.content_only, self.gamma_cold = content_only, gamma_cold
        kind = "Icerik-KNN" if content_only else ("Hibrit-KNN" if gamma > 0 else "Item-KNN")
        self.name = name or f"{kind}(k={k},lambda={shrink},gamma={gamma},tau={tau})"

    def fit(self, R: sp.csr_matrix, ts: sp.csr_matrix | None = None):
        """Egitim: her film icin en yakin k komsuyu sec; tau icin her puanin "yasini" hesapla.

        ts: R ile ayni hucrelerde puanlarin zamani (Unix saniyesi). Verilmezse tazelik uygulanmaz.
        """
        # --- 1) Komsu grafigi: S_[i, j] = i'nin en yakin k komsusundan biriyse benzerlik, degilse 0 -----------
        self.S_ = neighbor_graph(self.c, self.k, self.shrink, self.gamma, content_only=self.content_only,
                                 gamma_cold=self.gamma_cold)

        # --- 2) Puan yaslari (tazelik icin) ---------------------------------------------------------------
        # yas = kullanicinin EN SON puanindan bu puana kac gun gecmis. Son puan: 0 gun, bir yil once: 365 gun.
        self.age_ = None
        if ts is not None:
            ts = ts.tocsr().astype(np.float64)
            # Her kullanicinin en son puan zamani. reduceat bos satirda hata verdigi icin yalnizca dolu satirlar.
            dolu = np.diff(ts.indptr) > 0
            son = np.zeros(ts.shape[0])
            if ts.nnz:
                son[dolu] = np.maximum.reduceat(ts.data, ts.indptr[:-1][dolu])
            # Her hucre icin: (kullanicinin son zamani - bu puanin zamani) / 86400 saniye = gun
            yas = ts.copy()
            yas.data = ((np.repeat(son, np.diff(ts.indptr)) - ts.data) / 86400.0).astype(np.float32)
            self.age_ = yas
        return self

    def score(self, R_rows: sp.csr_matrix, self_idx=None) -> np.ndarray:
        """Kullanicilarin her film icin skoru: skor(u, i) = SUM_j s_ij * (r_uj - mu_u) * exp(-yas_uj / tau).

        R_rows  : skorlanacak kullanicilarin puan satirlari
        self_idx: bu satirlarin egitimdeki kullanici numaralari (yaslari bulmak icin). Web sitesindeki yeni bir
                  kullanicinin zaman bilgisi yoktur; o zaman tazelik uygulanmaz.
        """
        R_rows = R_rows.tocsr()

        # 1) Oyun yonu: her puandan kullanicinin ortalamasini cikar (r_uj - mu_u). Sevdigi film +, sevmedigi -.
        sapma = center_rows(R_rows, user_means(R_rows))

        # 2) Tazelik: her sapmayi exp(-yas / tau) ile carp. 0 gun -> 1, 365 gun -> 0,37, 3 yil -> 0,05.
        if self.age_ is not None and self.tau and self_idx is not None:
            agirlik = self.age_[np.asarray(self_idx)].tocsr()
            agirlik.data = np.exp(-agirlik.data / self.tau).astype(np.float32)
            sapma = sapma.multiply(agirlik).tocsr()

        # 3) Oylari topla: (kullanici x film) @ (film x film)^T  ->  formuldeki SUM_j.
        #    S_'nin i. satiri i'nin komsulari; yalnizca kullanicinin puanladigi komsular katki verir.
        #    Tek bir matris carpimi tum kullanicilar x tum filmler icin skoru birden hesaplar.
        return (sapma @ self.S_.T).toarray()


class UserKNN:
    """Kullanici bazli KNN (karsilastirma icin): "sana benzeyen kisiler neyi sevmis?"

    Item-KNN ile ayni fikir, ters yonde: komsular filmler degil KULLANICILAR. Sonuc Item-KNN ile istatistiksel olarak
    ayni cikti (NDCG@10 0,126 vs 0,124); Item-KNN'i komsulari onceden hesaplanabildigi (hizli) ve "Up'i sevdigin icin"
    diye aciklanabildigi icin sectik. 162 bin kullanicinin hepsiyle benzerlik pahali oldugu icin komsular rastgele
    bir kullanici havuzundan (pool) secilir; degerlendirilen kullanicinin kendisi haric tutulur.
    """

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
