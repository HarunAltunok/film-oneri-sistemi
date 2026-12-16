"""Etkileşimli V7 paketinden statik proje sayfası oluşturur."""

import argparse
import gzip
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHUNK = 12_000_000


def build(deck: Path, assets: Path, out: Path):
    html = deck.read_text(encoding="utf-8")
    marker = "\ngo(0);\n</script>"
    if html.count(marker) != 1 or 'id="demo"' not in html:
        raise ValueError("Perde-Sunum-v7.html bekleniyor")
    html = html.replace(
        marker,
        '\ngo(0);\nif(location.hash==="#dene"){go(sections.indexOf(el("demo")));el("launch").click()}\n</script>',
    )
    data = gzip.compress(html.encode(), compresslevel=4, mtime=0)
    chunks = (len(data) + CHUNK - 1) // CHUNK
    out.mkdir(parents=True, exist_ok=True)
    for name in ("deney.csv", "index.html"):
        shutil.copyfile(ROOT / name, out / name)
    for name in ("stairs.mp4", "stairs.jpg", "ozet.mp4", "ag.jpg", "fonts.css"):
        shutil.copyfile(assets / name, out / name)
    script = (ROOT / "main.js").read_text().replace("CHUNK_COUNT", str(chunks))
    (out / "main.js").write_text(script)
    for i in range(chunks):
        (out / f"perde{i}.bin").write_bytes(data[i * CHUNK : (i + 1) * CHUNK])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("deck", type=Path)
    parser.add_argument("assets", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    build(args.deck, args.assets, args.out)
