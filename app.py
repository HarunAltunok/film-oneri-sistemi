import math
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from filmrec.recommend import Recommender

app = FastAPI(title="Film Öneri Sistemi")
rec = Recommender()

# Demo profilleri (ekip/demo_senaryolari.md ile birebir)
DEMO_TANIMLARI = [
    {
        "id": "animasyon",
        "ad": "Animasyon sever",
        "aciklama": "Pixar ve aile animasyonları (Önerilen açılış)",
        "filmler": [
            ("Toy Story", 1995),
            ("Finding Nemo", 2003),
            ("Ratatouille", 2007),
            ("Up", 2009),
        ],
    },
    {
        "id": "bilimkurgu",
        "ad": "Bilimkurgu ve aksiyon klasikleri",
        "aciklama": "Kült bilimkurgu ve 80–90'lar aksiyonu",
        "filmler": [
            ("Matrix", 1999),
            ("Star Wars", 1977),
            ("Terminator 2", 1991),
            ("Aliens", 1986),
            ("Jurassic Park", 1993),
        ],
    },
    {
        "id": "korku",
        "ad": "Korku ve gerilim",
        "aciklama": "Klasik korku ve modern gerilim",
        "filmler": [
            ("The Shining", 1980),
            ("Alien", 1979),
            ("Get Out", 2017),
            ("The Conjuring", 2013),
        ],
    },
]


def temiz(x):
    """NaN/Inf ve numpy tiplerini geçerli JSON tiplerine çevirir."""
    if isinstance(x, dict):
        return {k: temiz(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [temiz(v) for v in x]
    if hasattr(x, "tolist"):
        return temiz(x.tolist())
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        return None
    return x


def _film_bul(sorgu: str, yil: int) -> int | None:
    sonuclar = rec.search(sorgu, 15)
    for fid in sonuclar:
        bilgi = rec.info(fid)
        if bilgi.get("year") == yil:
            return int(fid)
    return int(sonuclar[0]) if sonuclar else None


def _profilleri_hazirla():
    cikti = []
    for p in DEMO_TANIMLARI:
        puanlar = {}
        filmler = []
        for sorgu, yil in p["filmler"]:
            fid = _film_bul(sorgu, yil)
            if fid is not None:
                puanlar[str(fid)] = 5.0
                filmler.append(temiz(rec.info(fid)))
        cikti.append({
            "id": p["id"],
            "ad": p["ad"],
            "aciklama": p["aciklama"],
            "puanlar": puanlar,
            "filmler": filmler,
        })
    return cikti


DEMO_PROFILLER = _profilleri_hazirla()


class Puanlar(BaseModel):
    puanlar: dict[int, float]
    n: int = 20
    genres: list[str] | None = None


@app.get("/api/profiller")
def profiller():
    return DEMO_PROFILLER


@app.get("/api/kolaj")
def kolaj():
    pop = temiz(rec.popular(30))
    return [m["poster_path"] for m in pop if m.get("poster_path")][:24]

@app.get("/api/sahneler")
def sahneler(limit: int = 80):
    df = rec.items
    gecerli = df[df["backdrop_path"].notna() & (df["backdrop_path"].astype(str).str.strip() != "")]
    bilinen = gecerli[
        (gecerli["vote_count"].fillna(0) >= 1200)
        | (gecerli["n_ratings"].fillna(0) >= 3000)
    ]
    havuz = bilinen if len(bilinen) >= 50 else gecerli
    secilen = havuz.sample(n=min(limit, len(havuz)))

    sonuc = []
    for _, row in secilen.iterrows():
        r = temiz(row.to_dict())
        bp = r.get("backdrop_path")
        if not bp:
            continue
        sonuc.append({
            "title": r.get("title_tr") or r.get("title") or r.get("title_en") or "Film",
            "year": r.get("year"),
            "backdrop": f"https://image.tmdb.org/t/p/w1280{bp}",
        })
    return sonuc

@app.get("/api/ara")
def ara(q: str, n: int = 12):
    if not q.strip():
        return []
    return temiz([rec.info(i) for i in rec.search(q, n)])


@app.get("/api/film/{film_id}")
def film(film_id: int):
    if film_id not in rec.items.index:
        raise HTTPException(status_code=404, detail="Film bulunamadı")
    r = temiz(rec.items.loc[film_id].to_dict())
    temel = temiz(rec.info(film_id))
    return {
        **temel,
        "overview": r.get("overview_tr") or r.get("overview_en"),
        "trailer_key": r.get("trailer_key"),
        "backdrop_path": r.get("backdrop_path"),
        "directors": r.get("directors") or [],
        "cast": (r.get("cast") or [])[:5],
        "runtime": r.get("runtime"),
        "vote_average": r.get("vote_average"),
        "vote_count": r.get("vote_count"),
        "providers_tr": r.get("providers_tr") or r.get("watch_providers_tr") or [],
    }


@app.post("/api/oneri")
def oneri(p: Puanlar):
    if p.genres:
        return temiz(rec.recommend(p.puanlar, n=p.n, genres=p.genres))
    return temiz(rec.recommend(p.puanlar, n=p.n))


@app.post("/api/yeni")
def yeni(p: Puanlar):
    return temiz(rec.new_releases(p.puanlar, n=p.n))


@app.get("/api/benzer/{film_id}")
def benzer(film_id: int, n: int = 12):
    if film_id not in rec.items.index:
        raise HTTPException(status_code=404, detail="Film bulunamadı")
    return temiz(rec.similar(film_id, n))


@app.get("/api/populer")
def populer(n: int = 20):
    return temiz(rec.popular(n))


Path("site").mkdir(exist_ok=True)
if Path("reports").exists():
    app.mount("/reports", StaticFiles(directory="reports"), name="reports")
app.mount("/", StaticFiles(directory="site", html=True), name="site")