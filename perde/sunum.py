"""Sunumu ve tarayıcı uygulamasını internet gerektirmeyen tek HTML olarak birleştir."""

import argparse
import base64
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"


def package(product: Path, out: Path):
    page = (SITE / "sunum.html").read_text(encoding="utf-8")
    assets = SITE / "perde"
    if out.resolve() in {product.resolve(), (SITE / "sunum.html").resolve()}:
        raise ValueError("Paket için kaynaklardan ayrı bir yol seçin.")
    for file in ["fonts.css", "sunum.css"]:
        css = (assets / file).read_text(encoding="utf-8")
        for name in ("afis.jpg", "acilis.jpg"):
            if f"url({name})" in css:
                data = base64.b64encode((assets / name).read_bytes()).decode()
                css = css.replace(f"url({name})", f"url(data:image/jpeg;base64,{data})")
        page = page.replace(f'<link rel="stylesheet" href="perde/{file}">', f"<style>{css}</style>")
    for file in ["engine.js", "iz.js", "konusma.js", "sunum.js"]:
        script = (assets / file).read_text(encoding="utf-8").replace("</script", r"<\/script")
        if file == "engine.js":
            script = "/*" + (assets / "THREE-LICENSE.txt").read_text() + "*/\n" + script
        page = page.replace(f'<script src="perde/{file}"></script>', f"<script>{script}</script>")
    child = product.read_text(encoding="utf-8").replace("</script", r"<\/script")
    if 'id="payload"' not in child or "perde:ready" not in child:
        raise ValueError("Önce güncel Perde uygulamasını derleyin.")
    if "<!--BUNDLE-->" not in page or 'src="perde/' in page or 'href="perde/' in page:
        raise ValueError("Sunum kaynakları değişmiş.")
    # Büyük dizi yalnızca bir kez ayrıştırılır. Çocuk pencereye HTML kabuğunu geçir.
    start = child.index('id="payload">') + len('id="payload">')
    end = child.index(r"<\/script", start)
    payload = child[start:end]
    child = child[:start] + child[end:]
    markup = f'<script id="productHTML" type="text/plain">{child}</script>'
    data = f'<script id="catalogData" type="application/json">{payload}</script>'
    page = page.replace("<!--BUNDLE-->", markup + data)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(out, out.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--product", type=Path, default=SITE / "Perde.html")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    package(args.product, args.out)
