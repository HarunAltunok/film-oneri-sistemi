"""Film-film benzerligi: "iki film ne kadar benzer?" sorusunun cevabi. Modelin egitimi bu dosyada.

Yontemin adi: ogeye dayali isbirlikci filtreleme (item-based collaborative filtering).
Fikir: Ayni kisiler tarafindan benzer sekilde begenilen iki film birbirine benzer.
("Bu urunu alanlar sunlari da aldi" ozelliginin mantigi.)

Uc buyuk tablo (her biri n_film x n_film, yaklasik 13 bin x 13 bin) BIR KEZ hesaplanir;
sonraki tum KNN ayarlari bu tablolardan turetilir:
  S_cf : davranis benzerligi  - insanlarin iki filme verdigi tepkiler ne kadar ayni yonde? (-1 ... +1)
  N    : ortak izleyici sayisi - iki filmi birlikte puanlamis kac kisi var? (benzerlige ne kadar guveniriz?)
  S_g  : icerik benzerligi    - Tag Genome etiketlerine gore iki film ne kadar benzer? (4. adim: hibrit)

Hibrit benzerlik (bu projenin KNN'i, blend_rows):
  w_ij = n_ij / (n_ij + lambda)                      guven: ortak izleyici coksa ~1, azsa ~0
  s_ij = w_ij * S_cf_ij + (1 - w_ij) * gamma * S_g_ij
Klasik "shrinkage" (s = w * S_cf) az kanitta benzerligi SIFIRA ceker; biz az kanitta ICERIGE cekiyoruz.
gamma = 0 klasik KNN'dir; hic puani olmayan (yeni) bir filmde benzerlik tamamen icerikten gelir.

Olcek: Genome benzerlikleri davranis benzerliklerinden ~7 kat buyuk cikiyor (tipik en iyi-100 komsu:
S_cf ~0.08, S_g ~0.54). S_g bu orana gore kucultulur; boylece gamma = 1 "icerik ve davranis ayni olcekte" demektir.
"""
from dataclasses import dataclass
import numpy as np
import scipy.sparse as sp
from sklearn.preprocessing import normalize
from filmrec.config import get_logger

# Terminale "similarity | ..." etiketiyle mesaj yazan kayitci
log = get_logger("similarity")


@dataclass
class Components:
    """compute_components'in sonucu: benzerlik hesabi icin gereken her sey tek pakette.

    @dataclass: sadece veri tasiyan bir sinif; c.S_cf, c.N gibi alanlara isimle erisilir.
    """
    S_cf: np.ndarray            # davranis benzerligi (n_film x n_film), adjusted kosinus
    N: np.ndarray               # ortak izleyici sayisi (n_film x n_film); kosegen = filmin toplam puan sayisi
    S_g: np.ndarray | None      # icerik (Genome) benzerligi, S_cf olcegine getirilmis; Genome yoksa None
    has_genome: np.ndarray      # her film icin True/False: Genome'u var mi?
    scale: float = 1.0          # S_g'ye uygulanan olcek (tipik S_cf / tipik S_g)

    @property
    def unrated(self) -> np.ndarray:
        """Egitimde hic puani olmayan filmler. N'nin kosegeni (N[i, i]) i filmini puanlayan kisi sayisidir."""
        return np.diag(self.N) == 0


def typical_top_similarity(S: np.ndarray, k: int = 100, chunk: int = 2048) -> float:
    """Bir benzerlik tablosunun "tipik" buyuklugu: olcek oranini (S_cf / S_g) hesaplamak icin.

    Her film icin en benzer k (100) komsunun POZITIF benzerliklerinin ortalamasini al; sonra butun filmlerin
    bu ortalamalarinin ORTANCASINI (medyan) dondur. Ornek: S_cf icin ~0,08, S_g icin ~0,54 cikar.
    Neden yalnizca pozitifler? Komsu grafigi de yalnizca pozitifleri kullanir; negatifler ortalamayi sifira cekip
    orani patlatabilir. Neden ortanca? Uc degerlerden etkilenmez. Hic pozitif yoksa 0 dondurur.
    """
    n = S.shape[0]
    k = min(k, n - 1)                       # cok kucuk test verisinde k film sayisindan buyuk olmasin
    film_ortalamalari = []
    for bas in range(0, n, chunk):          # bellek tasmasin diye 2048 satirlik parcalar
        parca = S[bas:bas + chunk].copy()
        # Her filmin kendisiyle benzerligini -sonsuz yap: kendisi komsu sayilmasin
        parca[np.arange(parca.shape[0]), np.arange(bas, bas + parca.shape[0])] = -np.inf
        # np.partition: her satirin en buyuk k degerini one toplar (siralamadan; argsort'tan hizli)
        en_iyi = -np.partition(-parca, k - 1, axis=1)[:, :k]
        pozitif = np.where(en_iyi > 0, en_iyi, 0.0)
        adet = (en_iyi > 0).sum(axis=1)
        # Pozitiflerin ortalamasi; hic pozitifi olmayan satira (0'a bolme yerine) NaN yaz
        film_ortalamalari.append(np.divide(pozitif.sum(axis=1), adet, out=np.full(len(adet), np.nan),
                                           where=adet > 0))
    v = np.concatenate(film_ortalamalari)
    v = v[np.isfinite(v)]                   # NaN'lari at
    return float(np.median(v)) if len(v) else 0.0


def user_means(puanlar, lam=5.0):
    """Her kullanicinin ortalama puani, genel ortalamaya dogru biraz cekilmis ("buzulmus") hali.

    Formul: (kullanicinin puan toplami + lam * genel ortalama) / (kullanicinin puan sayisi + lam)
    Sezgi: kullanicinin puanlarina lam (=5) tane hayali "genel ortalama" puani eklemek gibi.
      - 1000 puani olan birinde etkisi gorunmez.
      - 20 puani olan birinin ortalamasini biraz yumusatir (az veriyle hesaplanan ortalama guvenilmez).

    puanlar: seyrek matris, satir = kullanici, sutun = film. Sonuc: her kullanici icin bir sayi.
    """
    puanlar = puanlar.tocsr()
    genel_ortalama = float(puanlar.data.mean()) if puanlar.nnz else 3.5   # .data = yalnizca dolu hucreler
    toplam = np.asarray(puanlar.sum(axis=1)).ravel()                      # her satirin (kullanicinin) toplami
    adet = np.diff(puanlar.indptr)                                         # her satirdaki dolu hucre sayisi
    return ((toplam + lam * genel_ortalama) / (adet + lam)).astype(np.float32)


def center_rows(puanlar, ortalamalar):
    """Her puandan, puani veren kullanicinin ortalamasini cikarir ("adjusted" adimi).

    Ornek: Ayse'nin ortalamasi 4. Ayse bir filme 5 verdiyse -> +1 (ortalamasindan cok sevmis),
    2 verdiyse -> -2 (ortalamasindan az sevmis). Boylece her seye 5 veren "comert" ve her seye 2 veren
    "cimri" kullanicilar ayni olcege gelir.

    Bos hucreler (izlenmemis filmler) bos kalir; yalnizca dolu hucrelerden ortalama cikarilir.
    """
    merkezli = puanlar.tocsr().astype(np.float32, copy=True)
    # CSR matrisinde .data tum dolu hucreleri satir satir art arda tutar. np.diff(indptr) her satirda kac dolu
    # hucre oldugunu verir; np.repeat her kullanicinin ortalamasini o kadar tekrarlar ve .data'nin hizasina oturtur.
    merkezli.data -= np.repeat(ortalamalar, np.diff(merkezli.indptr))
    return merkezli


def _gram_dense(satirlar, chunk):
    """Tum satir ciftlerinin nokta carpimi: sonuc[i, j] = satir_i . satir_j  (yani satirlar @ satirlar.T).

    Satirlar boyu 1 olacak sekilde normalize edildiyse nokta carpimi = KOSINUS benzerligi. Boylece tek bir
    matris carpimi 87 milyon film ciftinin hepsinin benzerligini birden verir.
    Sonuc 13 bin x 13 bin x 4 byte = ~700 MB; ara hesaplar bellegi sisirmesin diye chunk (1024) satirlik
    parcalar halinde doldurulur.
    """
    n = satirlar.shape[0]
    devrik = satirlar.T.tocsr()
    sonuc = np.empty((n, n), dtype=np.float32)
    for bas in range(0, n, chunk):
        sonuc[bas:bas + chunk] = (satirlar[bas:bas + chunk] @ devrik).toarray()
    return sonuc


def genome_similarity(G: np.ndarray) -> np.ndarray:
    """Icerik benzerligi S_g: Genome vektorlerinin (her film = 1.128 etiket puani) kosinusu.

    Adjusted kosinusun icerik versiyonu: once her ETIKETIN butun filmlerdeki ortalamasi cikarilir. Neden?
    "original", "good" gibi bazi etiketler neredeyse her filmde yuksek. Cikarmazsak her film birbirine benzer
    gorunur ("film olma" ortak sinyali). Cikarinca geriye her filmin kendine ozgu yanlari kalir.
    """
    merkezli = G - G.mean(axis=0, keepdims=True)          # her sutundan (etiketten) o sutunun ortalamasi
    # Her satiri boyuna bol (boy 1 olsun); 1e-9: tamamen sifir satirda 0'a bolmeyi onler
    birim = merkezli / np.maximum(np.linalg.norm(merkezli, axis=1, keepdims=True), 1e-9)
    return (birim @ birim.T).astype(np.float32)           # birim vektorlerin nokta carpimi = kosinus


def compute_components(R, genome, genome_items, chunk=1024):
    """Uc benzerlik tablosunu (S_cf, N, S_g) hesaplar.

    R            : seyrek puan matrisi, satir = kullanici, sutun = film (egitim puanlari)
    genome       : Genome matrisi (Genome'u olan filmler x 1128 etiket) ya da None
    genome_items : genome satirlarinin hangi filmlere ait oldugu (film numaralari)
    """
    n_film = R.shape[1]

    # --- 1) S_cf: davranis benzerligi (adjusted kosinus) ------------------------------------------------
    # a) Her puandan kullanicinin ortalamasini cikar (comert / cimri farki gider)
    merkezli = center_rows(R, user_means(R))
    # b) Devir: satirlar artik filmler, sutunlar kullanicilar. Her film = 162 bin sayilik bir vektor.
    film_kullanici = merkezli.T.tocsr()
    # c) Her film vektorunu boyu 1 olacak sekilde bol (normalize). Boylece nokta carpimi = kosinus.
    # d) Tum film ciftlerinin nokta carpimi -> S_cf[i, j] = i ve j filmlerinin benzerligi (-1 ... +1)
    log.info("S_cf (adjusted kosinus) hesaplaniyor: %d film", n_film)
    S_cf = _gram_dense(normalize(film_kullanici, axis=1).astype(np.float32).tocsr(), chunk)

    # --- 2) N: ortak izleyici sayisi -----------------------------------------------------------------------
    # Her puani 1 yap ("izledi mi?"). Ayni matris carpimi bu sefer iki filmi BIRLIKTE puanlayan kisi sayisini
    # verir: N[i, j]. Kosegen N[i, i] = filmin toplam puan sayisi. Guven agirligi w = n / (n + lambda) bundan.
    izledi_mi = film_kullanici.copy()
    izledi_mi.data[:] = 1.0
    log.info("N (ortak izleyici) hesaplaniyor")
    N = _gram_dense(izledi_mi.astype(np.float32).tocsr(), chunk)

    # --- 3) S_g: icerik (Genome) benzerligi ----------------------------------------------------------------
    genome_var = np.zeros(n_film, dtype=bool)            # her film icin: Genome'u var mi?
    S_g = None
    if genome is not None:
        # a) Genome yalnizca bazi filmler icin var. Butun filmleri kapsayan bir tabloya yerlestir;
        #    Genome'u olmayan filmlerin satiri sifir kalir.
        genome_tum = np.zeros((n_film, genome.shape[1]), dtype=np.float32)
        genome_tum[genome_items] = genome
        genome_var[genome_items] = True
        # b) Icerik kosinusu; Genome'u olmayan filmin icerik benzerligi 0 (bilgi yoksa benzerlik de yok)
        log.info("S_g (Tag Genome) hesaplaniyor")
        S_g = genome_similarity(genome_tum)
        S_g[~genome_var] = 0.0
        S_g[:, ~genome_var] = 0.0
        # c) Olcek: icerik benzerlikleri sayi olarak ~7 kat buyuk (tipik S_g ~0,54, S_cf ~0,08). Olduklari gibi
        #    toplansa icerik her seyi ezerdi. S_g'yi tipik S_cf / tipik S_g (~0,141) ile carparak ayni olcege getir.
        tipik_cf, tipik_g = typical_top_similarity(S_cf), typical_top_similarity(S_g)
        if tipik_cf > 0 and tipik_g > 0:
            scale = tipik_cf / tipik_g
        else:                                            # cok kucuk test verisinde hesaplanamazsa olcek 1
            log.warning("Olcek hesaplanamadi (tipik S_cf=%.3g, S_g=%.3g); olcek=1 kullaniliyor", tipik_cf, tipik_g)
            scale = 1.0
        S_g *= scale
        log.info("S_g olcegi: %.3f", scale)
        return Components(S_cf=S_cf, N=N, S_g=S_g, has_genome=genome_var, scale=scale)
    return Components(S_cf=S_cf, N=N, S_g=S_g, has_genome=genome_var)


def blend_rows(c: Components, rows: slice, shrink: float, gamma: float,
               gamma_cold: float | None = None, unrated: np.ndarray | None = None) -> np.ndarray:
    """HIBRIT FORMUL, bir satir parcasi icin:  s = w * S_cf + (1 - w) * gamma * S_g,   w = n / (n + lambda)

    Ne kadar guvendigimize gore davranis ve icerigi karistirir ("icerige dogru buzulme"):
      n buyuk (populer film cifti, ornek 21.410 ortak izleyici) -> w ~ 1    -> neredeyse tamamen davranis
      n kucuk (az izlenmis cift, ornek 9 ortak izleyici)         -> w ~ 0,08 -> cogunlukla icerik
      n = 0   (yeni film, hic puan yok)                          -> w = 0    -> tamamen icerik
    Klasik shrinkage (s = w * S_cf) az kanitta benzerligi SIFIRA ceker; biz az kanitta ICERIGE cekiyoruz.

    rows : hangi satirlar (filmler) hesaplanacak; butun tablo bellege sigmadigi icin parca parca.
    shrink: lambda (100). gamma: icerik agirligi (0,25; 0 = klasik KNN).
    gamma_cold, unrated: DENEY ayari (varsayilanda kapali). Iki filmden biri hic puanlanmamissa (yeni film)
        gamma yerine gamma_cold kullanilir; iki film de puanliysa formul degismez.
    """
    ortak = c.N[rows]                                    # n: ortak izleyici sayilari
    # Guven agirligi w. lambda = 0 ise: ortak izleyici varsa tam guven (1), yoksa 0.
    guven = ortak / (ortak + shrink) if shrink > 0 else (ortak > 0).astype(np.float32)
    davranis = guven * c.S_cf[rows]                      # w * S_cf
    if c.S_g is None:                                    # Genome hic yoksa: klasik KNN
        return davranis
    if gamma_cold is None or unrated is None or not unrated.any():
        # Formulun kendisi: davranis + (1 - w) * gamma * icerik
        return davranis + (1.0 - guven) * gamma * c.S_g[rows] if gamma > 0 else davranis
    # Deney: yeni filmlerin satir ve sutunlarinda gamma yerine gamma_cold
    gama = np.full(ortak.shape, gamma, dtype=np.float32)
    gama[unrated[rows]] = gamma_cold
    gama[:, unrated] = gamma_cold
    return davranis + (1.0 - guven) * gama * c.S_g[rows]


def neighbor_graph(c: Components, k: int, shrink: float, gamma: float, chunk: int = 1024,
                   content_only: bool = False, gamma_cold: float | None = None) -> sp.csr_matrix:
    """KNN'deki "K": her film icin en benzer k (50) filmi sec, gerisini at -> seyrek komsu tablosu (n x n).

    Sonuc S_[i, j]: j, i'nin en yakin k komsusundan biriyse benzerlik, degilse 0. 13 bin x 13 bin = 173 milyon
    hucre yerine 13 bin x 50 = 658 bin dolu hucre saklanir. Web sitesine giden models/neighbors bu tablodur.
    Yalnizca POZITIF benzerlikler tutulur: negatif benzerlik "zit zevk" demektir, komsu sayilmaz.

    content_only=True: hibrit yerine yalnizca icerik (Genome) benzerligi ("Icerik-KNN" karsilastirma modeli).
    """
    n = c.N.shape[0]
    k = min(k, n - 1)
    unrated = c.unrated if gamma_cold is not None else None
    satirlar, sutunlar, degerler = [], [], []           # seyrek tablo icin (satir, sutun, deger) ucluleri
    for bas in range(0, n, chunk):                       # 1024 filmlik parcalar (butun tablo bellege sigmaz)
        son = min(bas + chunk, n)
        # 1) Bu parcanin benzerlik satirlari: hibrit formul ya da yalnizca icerik
        if content_only:
            benzerlik = c.S_g[bas:son].copy() if c.S_g is not None else np.zeros((son - bas, n), np.float32)
        else:
            benzerlik = blend_rows(c, slice(bas, son), shrink, gamma, gamma_cold, unrated)
        # 2) Film kendi komsusu olmasin
        benzerlik[np.arange(son - bas), np.arange(bas, son)] = -np.inf
        # 3) Her satirin en buyuk k degerinin KONUMU (np.argpartition: siralamadan en buyuk k'yi bulur) ve degeri
        komsu = np.argpartition(-benzerlik, k - 1, axis=1)[:, :k]
        deger = np.take_along_axis(benzerlik, komsu, axis=1)
        # 4) Yalnizca pozitifleri tut ve (satir, sutun, deger) olarak biriktir
        pozitif = deger > 0
        satirlar.append(np.repeat(np.arange(bas, son), k).reshape(-1, k)[pozitif])
        sutunlar.append(komsu[pozitif])
        degerler.append(deger[pozitif])
    # 5) Biriken uclulerden seyrek matris kur
    return sp.csr_matrix((np.concatenate(degerler), (np.concatenate(satirlar), np.concatenate(sutunlar))),
                         shape=(n, n), dtype=np.float32)
