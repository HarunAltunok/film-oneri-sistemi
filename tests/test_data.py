"""Veri asamalarinin birim testleri (sentetik veri; ham veri gerektirmez, CI'da calisir)."""
import numpy as np
import pandas as pd
import pytest

from filmrec.data.catalog_ml import clean_title
from filmrec.data.filter import kcore
from filmrec.data.merge import map_genres
from filmrec.data.split import temporal_split
from filmrec.data.tmdb import parse_movie


@pytest.mark.parametrize("raw, title, year, alt", [
    ("Matrix, The (1999)", "The Matrix", 1999, None),
    ("Seven (a.k.a. Se7en) (1995)", "Seven", 1995, "Se7en"),
    ("City of Lost Children, The (Cité des enfants perdus, La) (1995)", "The City of Lost Children", 1995,
     "La Cité des enfants perdus"),
    ("Postman, The (Postino, Il) (1994)", "The Postman", 1994, "Il Postino"),
    ("Toy Story (1995)", "Toy Story", 1995, None),
    ("Hyena Road", "Hyena Road", None, None),
    ("Babylon 5 (1994-1998)", "Babylon 5", 1994, None),
])
def test_clean_title(raw, title, year, alt):
    assert clean_title(raw) == (title, year, alt)


def test_kcore_removes_until_stable():
    # film 3 yalnizca 1 puanli -> silinir; sonra kullanici 9 tek puana duser -> silinir
    r = pd.DataFrame({
        "userId": [1, 1, 2, 2, 3, 3, 9, 9],
        "movieId": [1, 2, 1, 2, 1, 2, 1, 3],
        "rating": 4.0, "timestamp": 0,
    })
    out, rounds = kcore(r, min_item=2, min_user=2)
    assert set(out["movieId"]) == {1, 2}
    assert 9 not in set(out["userId"])
    assert rounds[-1]["ratings"] == len(out)


def test_temporal_split_order_and_sizes():
    r = pd.DataFrame({"user": np.repeat([0, 1], [10, 30]),
                      "ts": np.concatenate([np.arange(10), np.arange(30)]),
                      "item": 0, "rating": 4.0})
    lab = temporal_split(r, test_frac=0.2, val_frac=0.1)
    for u in (0, 1):
        sub = r[r.user == u].assign(lab=lab[r.user == u])
        assert sub[sub.lab == "fit"].ts.max() < sub[sub.lab == "val"].ts.min()
        assert sub[sub.lab == "val"].ts.max() < sub[sub.lab == "test"].ts.min()
    assert (lab[r.user == 1] == "test").sum() == 6       # 30 * 0.2
    assert (lab[r.user == 0] == "test").sum() == 2


FAKE_TMDB = {
    "id": 603, "imdb_id": "tt0133093", "title": "The Matrix", "original_title": "The Matrix",
    "original_language": "en", "overview": "A hacker learns...", "tagline": "Welcome to the Real World.",
    "release_date": "1999-03-30", "runtime": 136, "genres": [{"id": 1, "name": "Science Fiction"}],
    "production_countries": [{"iso_3166_1": "US"}], "poster_path": "/p.jpg", "backdrop_path": "/b.jpg",
    "vote_average": 8.2, "vote_count": 25000, "popularity": 80.0, "budget": 63000000, "revenue": 0,
    "status": "Released",
    "credits": {"cast": [{"name": "B", "order": 1, "character": "Trinity"}, {"name": "A", "order": 0}],
                "crew": [{"name": "Lana", "job": "Director", "department": "Directing"},
                         {"name": "Lana", "job": "Writer", "department": "Writing"}]},
    "keywords": {"keywords": [{"name": "simulated reality"}]},
    "videos": {"results": [{"site": "YouTube", "type": "Teaser", "key": "x"},
                           {"site": "YouTube", "type": "Trailer", "key": "abc", "official": True,
                            "iso_639_1": "en"}]},
    "translations": {"translations": [{"iso_639_1": "tr", "data": {"title": "Matrix", "overview": "Bir hacker..."}}]},
    "release_dates": {"results": [{"iso_3166_1": "TR", "release_dates": [{"certification": "15+"}]}]},
    "watch/providers": {"results": {"TR": {"flatrate": [{"provider_name": "Netflix"}]}}},
}


def test_parse_movie_fields():
    m = parse_movie(FAKE_TMDB)
    assert m["tmdb_id"] == 603 and m["title_tr"] == "Matrix" and m["overview_tr"] == "Bir hacker..."
    assert m["tagline_tr"] is None                         # ceviri yoksa bos
    assert m["cast"] == ["A", "B"]                         # 'order' sirasina gore
    assert m["directors"] == ["Lana"] and m["writers"] == ["Lana"]
    assert m["trailer_key"] == "abc"                       # teaser degil, resmi fragman
    assert m["certification_tr"] == "15+" and m["providers_tr"] == ["Netflix"]
    assert m["revenue"] is None                            # 0 -> bilinmiyor


def test_map_genres_handles_missing_and_maps():
    assert map_genres(["Science Fiction", "Family", "Drama"]) == ["Sci-Fi", "Children", "Drama"]
    assert map_genres(float("nan")) == [] and map_genres(None) == []
