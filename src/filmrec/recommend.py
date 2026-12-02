"""Cikarim (inference): models/ paketiyle oneri, aciklama ve benzer filmler. Web sitesi bunu kullanir.

25 milyon puana ihtiyac yoktur; yalnizca export asamasinin urettigi birkac MB'lik paket yuklenir.

    from filmrec.recommend import Recommender
    rec = Recommender()
    ids = rec.search("matrix")                     # film ara
    rec.recommend({ids[0]: 5.0, ...}, n=10)        # oneri + gerekce
    rec.similar(ids[0])                            # benzer filmler (davranis / icerik ayrimi)

Komut satiri:  python -m filmrec.recommend --like "Matrix" --like "Inception" --dislike "Titanic"
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

from filmrec.config import MODELS, read_json


class Recommender:
    def __init__(self, model_dir: Path = MODELS):
        self.card = read_json(model_dir / "model_card.json")
        self.items = pd.read_parquet(model_dir / "items.parquet").set_index("item", drop=False)
        nb = pd.read_parquet(model_dir / "neighbors.parquet")
        n = int(self.items["item"].max()) + 1
        self.nb = nb
        self.S = sp.csr_matrix((nb["sim"].to_numpy(), (nb["item"].to_numpy(), nb["neighbor"].to_numpy())),
                               shape=(n, n))
        self._pair = nb.set_index(["item", "neighbor"])
        self.global_mean = float(self.card["global_mean"])
        self.lam = float(self.card.get("user_mean_shrink", 5.0))

    # ---------------------------------------------------------------- arama
    def search(self, query: str, limit: int = 10) -> list[int]:
        # Noktalama ve fazla bosluk yok sayilir: "avengers endgame" -> "Avengers: Endgame" bulunur
        # ("İ".lower() Python'da "i" + ayri bir nokta isareti (U+0307) olur; o nokta silinir ki "İçin" -> "için")
        sade = lambda s: " ".join(re.sub(r"[^\w]+", " ", s.lower().replace("̇", "")).split())  # noqa: E731
        q = sade(query)
        it = self.items
        # Dort adin hepsinde ara: MovieLens adi, TMDB Ingilizce adi ("Endgame" burada), Turkce ad, alternatif ad
        hay = (it["title"].fillna("") + " | " + it["title_en"].fillna("") + " | " + it["title_tr"].fillna("")
               + " | " + it["alt_title"].fillna(""))
        hit = it[hay.map(sade).str.contains(q, regex=False)]
        return hit.sort_values("pop_rank")["item"].head(limit).tolist()

    def info(self, item: int) -> dict:
        r = self.items.loc[item]
        # Ekranda gosterilecek ad: Turkce ad -> yoksa TMDB Ingilizce adi -> yoksa MovieLens adi
        en = r["title_en"] if isinstance(r.get("title_en"), str) else r["title"]
        return {"item": int(item), "title": r["title_tr"] if isinstance(r.get("title_tr"), str) else en,
                "title_en": en, "year": None if pd.isna(r["year"]) else int(r["year"]),
                "genres": list(r["genres"]), "tags": self._tags(item)[:5],
                "poster_path": r.get("poster_path"), "n_ratings": int(r["n_ratings"]),
                "is_new": r.get("source") == "tmdb_new"}

    def _tags(self, item: int) -> list[str]:
        """Gercek ya da (yeni filmlerde) TMDB metninden tahmin edilmis Genome etiketleri."""
        t = self.items.loc[item, "genome_tags"]
        return [] if t is None or (isinstance(t, float) and np.isnan(t)) else list(t)

    # ---------------------------------------------------------------- oneri
    def _centered(self, ratings: dict[int, float]) -> tuple[np.ndarray, np.ndarray]:
        idx = np.array(list(ratings), dtype=int)
        val = np.array(list(ratings.values()), dtype=np.float32)
        mu = (val.sum() + self.lam * self.global_mean) / (len(val) + self.lam)
        return idx, val - mu

    def recommend(self, ratings: dict[int, float], n: int = 10, genres: list[str] | None = None,
                  min_year: int | None = None, explain: bool = True, only_new: bool = False) -> list[dict]:
        """ratings: {film: puan (0.5-5)}. Skor(i) = sum_j s_ij (r_j - mu). Puanlananlar onerilmez.
        only_new=True: yalnizca 2020-2026 yeni filmler arasindan ("yeni filmler" rafi)."""
        if not ratings:
            return self.popular(n)
        idx, dev = self._centered(ratings)
        d = np.zeros(self.S.shape[1], dtype=np.float32)
        d[idx] = dev
        score = self.S @ d
        score[idx] = -np.inf
        mask = np.ones_like(score, dtype=bool)
        if genres:
            gs = set(genres)
            mask &= self.items["genres"].map(lambda g: bool(gs & set(g))).reindex(range(len(score)),
                                                                                 fill_value=False).to_numpy()
        if min_year:
            mask &= (self.items["year"].reindex(range(len(score))).fillna(0).to_numpy() >= min_year)
        if only_new and "source" in self.items:
            mask &= (self.items["source"].reindex(range(len(score))) == "tmdb_new").to_numpy()
        score[~mask] = -np.inf
        top = np.argsort(-score)[:n]
        top = top[np.isfinite(score[top]) & (score[top] > 0)]
        out = []
        for i in top:
            rec = {**self.info(int(i)), "score": float(score[i])}
            if explain:
                rec["because"] = self.explain(int(i), idx, dev)
            out.append(rec)
        return out

    def explain(self, item: int, idx: np.ndarray, dev: np.ndarray, top: int = 3) -> list[dict]:
        """Hangi begenilen filmler bu oneriye ne kadar katki verdi; katki davranistan mi icerikten mi?"""
        row = self.S.getrow(item)
        sims = dict(zip(row.indices.tolist(), row.data.tolist(), strict=True))
        contrib = [(j, sims.get(int(j), 0.0) * v) for j, v in zip(idx, dev, strict=True)]
        contrib = sorted([c for c in contrib if c[1] > 0], key=lambda c: -c[1])[:top]
        total = sum(c[1] for c in contrib) or 1.0
        out = []
        tags_i = set(self._tags(item)[:15])
        for j, c in contrib:
            pr = self._pair.loc[(item, int(j))]
            tags_j = set(self._tags(int(j))[:15])
            kind = "davranis" if pr["w_behavior"] >= 0.5 else "icerik"
            out.append({"item": int(j), "title": self.info(int(j))["title"], "share": float(c / total),
                        "kind": kind, "n_common": int(pr["n_common"]), "shared_tags": sorted(tags_i & tags_j)[:5]})
        return out

    def similar(self, item: int, n: int = 10) -> list[dict]:
        sub = self.nb[self.nb["item"] == item].sort_values("rank").head(n)
        return [{**self.info(int(r.neighbor)), "sim": float(r.sim), "n_common": int(r.n_common),
                 "kind": "davranis" if r.w_behavior >= 0.5 else "icerik"} for r in sub.itertuples()]

    def new_releases(self, ratings: dict[int, float], n: int = 10, pop_weight: float | None = None,
                     explain: bool = True) -> list[dict]:
        """Yeni filmler rafi (2020-2026): raf icinde z(icerik skoru) + beta * z(log TMDB oy sayisi).

        Yeni filmlerin puani yok; skor tahmini Genome uzerinden icerik benzerliginden gelir. beta (model
        kartindaki new_shelf_pop_weight) TMDB populerligini katar; evaluate asamasinda olculdu.
        """
        beta = float(self.card.get("new_shelf_pop_weight", 1.0)) if pop_weight is None else pop_weight
        n_all = self.S.shape[0]
        it = self.items.reindex(range(n_all))
        shelf = (it["source"] == "tmdb_new").to_numpy() if "source" in it else np.zeros(n_all, bool)
        if not shelf.any():
            return []
        idx, dev = self._centered(ratings) if ratings else (np.array([], int), np.array([], np.float32))
        d = np.zeros(n_all, dtype=np.float32)
        d[idx] = dev
        content = (self.S @ d)[shelf]
        z = (content - content.mean()) / (content.std() + 1e-9) if content.std() > 0 else np.zeros_like(content)
        votes = np.log1p(it["vote_count"].fillna(0).to_numpy(dtype=float))[shelf] if "vote_count" in it \
            else np.zeros(int(shelf.sum()))
        zp = (votes - votes.mean()) / (votes.std() + 1e-9) if votes.std() > 0 else np.zeros_like(votes)
        total = z + beta * zp
        cand = np.where(shelf)[0]
        order = cand[np.argsort(-total)]
        order = [i for i in order if i not in set(idx.tolist())][:n]
        out = []
        for i in order:
            rec = {**self.info(int(i)), "score": float(total[np.searchsorted(cand, i)])}
            if explain:
                rec["because"] = self.explain(int(i), idx, dev) if len(idx) else []
            out.append(rec)
        return out

    def popular(self, n: int = 10) -> list[dict]:
        return [self.info(int(i)) for i in self.items.sort_values("pop_rank")["item"].head(n)]


def _cli() -> int:
    ap = argparse.ArgumentParser(description="Film onerisi (komut satiri)")
    ap.add_argument("--like", action="append", default=[], help="begendigin film (5 puan)")
    ap.add_argument("--dislike", action="append", default=[], help="begenmedigin film (1.5 puan)")
    ap.add_argument("-n", type=int, default=10)
    ap.add_argument("--yeni", action="store_true", help="yalnizca 2020-2026 yeni filmler rafi")
    a = ap.parse_args()
    rec = Recommender()
    ratings: dict[int, float] = {}
    for q, r in [(q, 5.0) for q in a.like] + [(q, 1.5) for q in a.dislike]:
        hit = rec.search(q, 1)
        if not hit:
            print(f"Bulunamadi: {q}")
            continue
        ratings[hit[0]] = r
        print(f"  {'+' if r > 3 else '-'} {rec.info(hit[0])['title_en']} ({rec.info(hit[0])['year']})")
    print()
    recs = rec.new_releases(ratings, n=a.n) if a.yeni else rec.recommend(ratings, n=a.n)
    for k, x in enumerate(recs, 1):
        why = "; ".join(f"{b['title']} [{b['kind']}"
                        + (f", {b['n_common']:,} ortak izleyici" if b["kind"] == "davranis" else
                           (f": {', '.join(b['shared_tags'][:3])}" if b["shared_tags"] else "")) + "]"
                        for b in x["because"]) or "populer yeni film"
        print(f"{k:2d}. {x['title_en']} ({x['year']}) - {', '.join(x['genres'][:3])}\n     cunku: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(_cli())
