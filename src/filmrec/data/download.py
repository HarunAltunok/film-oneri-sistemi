"""
Bu dosya dataları zip olarak indirip açmak için gerekli
Data seti pushlanmayacağı için gerekli.İçeriği anlamanıza gerek yok.

V1 - Ham veriyi indir, MD5 ile dogrula ve ac.

Cikti: data/raw/ml-25m/{ratings,movies,tags,links,genome-scores,genome-tags}.csv
Zip zaten varsa yeniden indirilmez; ama her calismada MD5 kontrol edilir.
"""
from __future__ import annotations

import hashlib
import shutil
import sys
import zipfile

import requests

from filmrec.config import RAW_DIR, RAW_ZIP, get_logger, params

FILES = ["ratings.csv", "movies.csv", "tags.csv", "links.csv", "genome-scores.csv", "genome-tags.csv"]
log = get_logger("download")


def md5sum(path, chunk: int = 1 << 20) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def fetch(url: str, dest) -> None:
    log.info("Indiriliyor: %s", url)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            shutil.copyfileobj(r.raw, f, length=1 << 20)
    tmp.rename(dest)


def expected_md5(url: str) -> str:
    md5_path = RAW_ZIP.with_name(RAW_ZIP.name + ".md5")
    if not md5_path.exists():
        fetch(url + ".md5", md5_path)
    return md5_path.read_text().split()[0].strip().lower()


def main() -> int:
    url = params()["data"]["url"]
    RAW_ZIP.parent.mkdir(parents=True, exist_ok=True)
    if not RAW_ZIP.exists():
        fetch(url, RAW_ZIP)

    want, got = expected_md5(url), md5sum(RAW_ZIP)
    if want != got:
        log.error("MD5 uyusmuyor (beklenen %s, bulunan %s). Zip'i silip yeniden calistirin.", want, got)
        return 1
    log.info("MD5 dogrulandi: %s", got)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(RAW_ZIP) as zf:
        for name in FILES:
            target = RAW_DIR / name
            with zf.open(f"ml-25m/{name}") as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst, length=1 << 20)
            log.info("  %-18s %8.1f MB", name, target.stat().st_size / 1e6)
    return 0


if __name__ == "__main__":
    sys.exit(main())
