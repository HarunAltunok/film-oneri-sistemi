"""Yollar, parametreler, gizli anahtarlar ve kucuk G/C yardimcilari. Tum asamalar buradan okur."""
from __future__ import annotations

import json
import logging
import os
from functools import cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw"
RAW_ZIP = RAW / "ml-25m.zip"
RAW_DIR = RAW / "ml-25m"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"
CACHE = ROOT / "data" / "cache"
REPORTS = ROOT / "reports"
MODELS = ROOT / "models"


@cache
def params() -> dict[str, Any]:
    with open(ROOT / "params.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def tmdb_key() -> str | None:
    """TMDB anahtarini .env ya da ortam degiskeninden okur. Degeri asla loglamaz."""
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    key = os.environ.get("TMDB_API_KEY", "").strip()
    return key or None


def get_logger(name: str) -> logging.Logger:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s | %(message)s",
                        datefmt="%H:%M:%S")
    return logging.getLogger(name)


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=_json_default), encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _json_default(o: Any) -> Any:
    try:
        import numpy as np

        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            return float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
    except ImportError:
        pass
    return str(o)
