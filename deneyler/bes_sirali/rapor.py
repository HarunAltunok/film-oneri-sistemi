"""Ölçümlerden bağımsız, ağ bağlantısı gerektirmeyen HTML raporu oluştur."""

import json
import sys
from pathlib import Path

from filmrec.config import ROOT


def build(work, output):
    data = json.loads((work / "results.json").read_text())
    data["exploration"] = json.loads((work / "explore.json").read_text())
    data["models"] = json.loads((work / "models.json").read_text())
    assert data["development"]["selection"] == "mix70"
    html = Path(__file__).with_name("rapor.html").read_text()
    fonts = (ROOT / "perde" / "fonts.css").read_text()
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)
    output.mkdir(parents=True, exist_ok=True)
    (output / "Perde-SASRec-HSTU.json").write_text(raw + "\n")
    (output / "Perde-SASRec-HSTU.html").write_text(
        html.replace("@@fonts@@", fonts).replace("@@data@@", raw.replace("<", "\\u003c"))
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
