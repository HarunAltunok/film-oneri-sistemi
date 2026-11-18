"""TMDB istemcisi: film detaylarini ceker, diske onbellekler ve duz bir kayda cevirir.

Tek istekte (append_to_response) alinanlar: ekip/oyuncular, anahtar kelimeler, fragmanlar,
ceviriler (Turkce baslik/ozet), Turkiye yas siniri ve Turkiye'de hangi platformda izlenebilecegi.

Kullanim kosullari: TMDB atif ister ("This product uses the TMDB API but is not endorsed or
certified by TMDB"). "Nerede izlenir" verisi JustWatch kaynaklidir ve JustWatch'a atif gerekir.
Anahtar asla loglanmaz; hata mesajlarinda URL yerine film numarasi yazilir.
"""
from __future__ import annotations

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests

from filmrec.config import CACHE, get_logger

API = "https://api.themoviedb.org/3"
APPEND = "credits,keywords,videos,translations,release_dates,watch/providers"
log = get_logger("tmdb")

FIELDS = [
    "tmdb_id", "imdb_id_tmdb", "title_en", "title_tr", "original_title", "original_language",
    "overview_en", "overview_tr", "tagline_en", "tagline_tr", "release_date", "runtime",
    "genres_tmdb", "countries", "directors", "writers", "cast", "cast_detail", "keywords",
    "poster_path", "backdrop_path", "trailer_key", "vote_average", "vote_count", "popularity",
    "budget", "revenue", "certification_tr", "providers_tr", "status",
]


class TMDB:
    """Yeniden deneme, hiz siniri (429) ve disk onbellegi olan kucuk istemci."""

    def __init__(self, key: str, cache_dir: Path = CACHE / "tmdb", max_retries: int = 5):
        self._key = key
        self.cache_dir = cache_dir
        self.max_retries = max_retries
        self._local = threading.local()

    def _session(self) -> requests.Session:
        if not hasattr(self._local, "s"):
            self._local.s = requests.Session()
        return self._local.s

    def get(self, path: str, **params) -> dict | None:
        for attempt in range(self.max_retries):
            try:
                r = self._session().get(f"{API}{path}", params={"api_key": self._key, **params}, timeout=30)
            except requests.RequestException as e:
                log.warning("%s: baglanti hatasi (%s), tekrar %d", path, type(e).__name__, attempt + 1)
                time.sleep(2 ** attempt)
                continue
            if r.status_code == 404:
                return None
            if r.status_code == 401:
                raise PermissionError("TMDB anahtari gecersiz (401). .env dosyasini kontrol edin.")
            if r.status_code == 429:
                time.sleep(float(r.headers.get("Retry-After", 2 ** attempt)))
                continue
            if r.status_code >= 500:
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            return r.json()
        raise RuntimeError(f"{path}: {self.max_retries} denemede yanit alinamadi")

    def movie(self, tmdb_id: int) -> dict | None:
        """Film detayini onbellekten ya da API'den getirir. Bulunamazsa None."""
        f = self.cache_dir / "movie" / f"{tmdb_id}.json"
        if f.exists():
            data = json.loads(f.read_text(encoding="utf-8"))
            return None if data.get("_not_found") else data
        data = self.get(f"/movie/{tmdb_id}", language="en-US", append_to_response=APPEND)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(data if data is not None else {"_not_found": True}), encoding="utf-8")
        return data

    def movies(self, ids: list[int], workers: int = 8) -> dict[int, dict | None]:
        out: dict[int, dict | None] = {}
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(self.movie, int(i)): int(i) for i in ids}
            for n, fut in enumerate(as_completed(futs), 1):
                out[futs[fut]] = fut.result()
                if n % 500 == 0:
                    log.info("  %d/%d film", n, len(ids))
        return out


def _tr(translations: list[dict], field: str) -> str | None:
    for t in translations:
        if t.get("iso_639_1") == "tr":
            v = (t.get("data") or {}).get(field)
            return v or None
    return None


def _trailer(videos: list[dict]) -> str | None:
    yt = [v for v in videos if v.get("site") == "YouTube" and v.get("type") == "Trailer"]
    if not yt:
        return None
    # once resmi, sonra Turkce/Ingilizce, sonra en eski yayin
    yt.sort(key=lambda v: (not v.get("official", False), v.get("iso_639_1") not in ("tr", "en"),
                           v.get("published_at", "")))
    return yt[0].get("key")


def _certification(release_dates: list[dict], country: str = "TR") -> str | None:
    for c in release_dates:
        if c.get("iso_3166_1") == country:
            for rd in c.get("release_dates", []):
                if rd.get("certification"):
                    return rd["certification"]
    return None


def parse_movie(d: dict[str, Any]) -> dict[str, Any]:
    """TMDB detay yanitini duz bir kayda cevirir (bkz. FIELDS)."""
    credits = d.get("credits") or {}
    crew, cast = credits.get("crew", []), sorted(credits.get("cast", []), key=lambda c: c.get("order", 999))
    translations = (d.get("translations") or {}).get("translations", [])
    providers = ((d.get("watch/providers") or {}).get("results") or {}).get("TR") or {}
    return {
        "tmdb_id": int(d["id"]),
        "imdb_id_tmdb": d.get("imdb_id") or None,
        "title_en": d.get("title"),
        "title_tr": _tr(translations, "title"),
        "original_title": d.get("original_title"),
        "original_language": d.get("original_language"),
        "overview_en": d.get("overview") or None,
        "overview_tr": _tr(translations, "overview"),
        "tagline_en": d.get("tagline") or None,
        "tagline_tr": _tr(translations, "tagline"),
        "release_date": d.get("release_date") or None,
        "runtime": d.get("runtime") or None,
        "genres_tmdb": [g["name"] for g in d.get("genres", [])],
        "countries": [c["iso_3166_1"] for c in d.get("production_countries", [])],
        "directors": [c["name"] for c in crew if c.get("job") == "Director"],
        "writers": list(dict.fromkeys(c["name"] for c in crew if c.get("department") == "Writing"))[:5],
        "cast": [c["name"] for c in cast[:10]],
        "cast_detail": [{"name": c["name"], "character": c.get("character"), "profile_path": c.get("profile_path")}
                        for c in cast[:10]],
        "keywords": [k["name"] for k in (d.get("keywords") or {}).get("keywords", [])],
        "poster_path": d.get("poster_path"),
        "backdrop_path": d.get("backdrop_path"),
        "trailer_key": _trailer((d.get("videos") or {}).get("results", [])),
        "vote_average": d.get("vote_average"),
        "vote_count": d.get("vote_count"),
        "popularity": d.get("popularity"),
        "budget": d.get("budget") or None,
        "revenue": d.get("revenue") or None,
        "certification_tr": _certification((d.get("release_dates") or {}).get("results", [])),
        "providers_tr": [p["provider_name"] for p in providers.get("flatrate", [])],
        "status": d.get("status"),
    }
