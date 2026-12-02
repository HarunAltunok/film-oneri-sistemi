"""Web sitesi JavaScript ile yapilacaksa: model paketini (models/) iki JSON dosyasina aktarir.

Kullanim (proje kok klasorunden):
    python ekip/json_aktar.py                 # film basina 50 komsu (Python Recommender ile birebir ayni sonuc)
    python ekip/json_aktar.py --komsu 20      # daha kucuk dosya, sonuclar cok az degisir

Cikti: ekip/web_veri/filmler.json   film bilgileri (baslik, afis, fragman, ozet, ...)
       ekip/web_veri/komsular.json  her filmin en benzer komsulari + oneri formulu sabitleri
Oneri formulunun JavaScript karsiligi: ekip/web_rehberi.md, "Yol B".
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

KOK = Path(__file__).resolve().parents[1]
MODELS = KOK / "models"
CIKIS = Path(__file__).resolve().parent / "web_veri"
AFIS = "https://image.tmdb.org/t/p/w500"
ARKAPLAN = "https://image.tmdb.org/t/p/w1280"


def _liste(x, n=None):
    """parquet'teki dizi alanlarini (numpy array ya da bos) JSON listesine cevirir."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return []
    return [str(v) for v in list(x)[:n]]


def _metin(x):
    return x if isinstance(x, str) and x else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--komsu", type=int, default=50, help="film basina saklanacak komsu (en fazla 50)")
    a = ap.parse_args()

    kart = json.loads((MODELS / "model_card.json").read_text())
    items = pd.read_parquet(MODELS / "items.parquet")
    nb = pd.read_parquet(MODELS / "neighbors.parquet")
    nb = nb[nb["rank"] <= a.komsu]

    filmler = []
    for r in items.itertuples():
        en = _metin(r.title_en) or r.title                   # TMDB Ingilizce adi, yoksa MovieLens adi
        filmler.append({
            "id": int(r.item),
            "baslik": _metin(r.title_tr) or en,               # Turkce baslik yoksa Ingilizce
            "baslik_en": en,
            "yil": None if pd.isna(r.year) else int(r.year),
            "turler": _liste(r.genres),
            "etiketler": _liste(r.genome_tags),              # Genome etiketleri (yeni filmlerde tahmini)
            "ozet": _metin(r.overview_tr) or _metin(r.overview_en),
            "yonetmen": _liste(r.directors),
            "oyuncular": _liste(r.cast, 5),
            "sure_dk": None if pd.isna(r.runtime) else int(r.runtime),
            "afis": AFIS + r.poster_path if _metin(r.poster_path) else None,
            "arkaplan": ARKAPLAN + r.backdrop_path if _metin(r.backdrop_path) else None,
            "fragman_youtube": _metin(r.trailer_key),
            "platformlar_tr": _liste(r.providers_tr),
            "yeni": r.source == "tmdb_new",                 # 2020-2026 filmi (MovieLens'te yok)
            "tmdb_oy": None if pd.isna(r.vote_count) else int(r.vote_count),
            "tmdb_puan": None if pd.isna(r.vote_average) else float(r.vote_average),
            "ml_puan_sayisi": int(r.n_ratings),
            "populerlik_sirasi": int(r.pop_rank),
        })

    # komsular: {film: [[komsu, benzerlik, tur, ortak_izleyici], ...]}  tur: 1 = davranis, 0 = icerik
    komsular = {}
    for item, g in nb.sort_values(["item", "rank"]).groupby("item"):
        komsular[int(item)] = [[int(n), round(float(s), 5), int(w >= 0.5), int(c)]
                               for n, s, w, c in zip(g["neighbor"], g["sim"], g["w_behavior"], g["n_common"],
                                                     strict=True)]

    CIKIS.mkdir(exist_ok=True)
    (CIKIS / "filmler.json").write_text(json.dumps(filmler, ensure_ascii=False))
    (CIKIS / "komsular.json").write_text(json.dumps({
        "sabitler": {"genel_ortalama": kart["global_mean"], "lam": kart.get("user_mean_shrink", 5.0),
                     "yeni_raf_beta": kart.get("new_shelf_pop_weight", 1.0)},
        "aciklama": "komsular[film] = [[komsu, benzerlik, tur(1=davranis,0=icerik), ortak_izleyici], ...]",
        "komsular": komsular,
    }, separators=(",", ":")))
    for f in ("filmler.json", "komsular.json"):
        print(f"{f}: {(CIKIS / f).stat().st_size / 1e6:.1f} MB")
    print(f"{len(filmler):,} film, {len(nb):,} komsuluk -> {CIKIS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
