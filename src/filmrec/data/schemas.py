"""Veri sozlesmeleri (pandera). Her asama ciktisini yazmadan once burada dogrular;
bozuk veri bir sonraki asamaya gecemez."""
from __future__ import annotations

import pandera.pandas as pa
from pandera.pandas import Check, Column, DataFrameSchema

TS_MIN = 788_918_400      # 1995-01-01 UTC
TS_MAX = 1_577_836_799    # 2019-12-31 UTC

RATINGS = DataFrameSchema(
    {
        "user": Column("int32", Check.ge(0)),
        "item": Column("int32", Check.ge(0)),
        "rating": Column("float32", [Check.in_range(0.5, 5.0), Check(lambda s: ((s * 2) % 1 == 0).all(),
                                                                       error="puanlar 0.5 adimli olmali")]),
        "ts": Column("int64", Check.in_range(TS_MIN, TS_MAX)),
    },
    unique=["user", "item"],
    strict=True,
    coerce=False,
    name="ratings",
)

ITEMS_ML = DataFrameSchema(
    {
        "item": Column("int32", Check.ge(0), unique=True),
        "movieId": Column("int32", Check.gt(0), unique=True),
        "n_ratings": Column("int64", Check.gt(0)),
        "mean_rating": Column("float32", Check.in_range(0.5, 5.0)),
    },
    strict=True,
    name="items_ml",
)

USERS = DataFrameSchema(
    {
        "user": Column("int32", Check.ge(0), unique=True),
        "userId": Column("int32", Check.gt(0), unique=True),
    },
    strict=True,
    name="users",
)


FILMS = DataFrameSchema(
    {
        "item": Column("int32", Check.ge(0), unique=True),
        "source": Column(str, Check.isin(["movielens", "tmdb_new"])),
        "movieId": Column("Int32", nullable=True),
        "tmdb_id": Column("Int64", nullable=True),
        "title": Column(str, Check.str_length(min_value=1)),
        "year": Column("Int64", Check.in_range(1874, 2027), nullable=True),
        "has_genome": Column(bool),
        "has_tmdb": Column(bool),
        "ml_n_ratings": Column("int64", Check.ge(0)),
    },
    strict=False,
    name="films",
)

SPLIT = DataFrameSchema(
    {
        "user": Column("int32", Check.ge(0)),
        "item": Column("int32", Check.ge(0)),
        "rating": Column("float32", Check.in_range(0.5, 5.0)),
        "ts": Column("int64", Check.in_range(TS_MIN, TS_MAX)),
    },
    strict=True,
    name="split",
)


def validate(df, schema: pa.DataFrameSchema):
    """Tum hatalari birlikte raporlar (lazy) ve dogrulanmis cerceveyi dondurur."""
    return schema.validate(df, lazy=True)
