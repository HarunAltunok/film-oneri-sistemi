"""Tek dosyalık V3'ü değiştirmeden, film planını bağımsız V4 paketine ekler."""

import os
import base64
import json
import re
from pathlib import Path

root = Path(os.environ["R"])
final = Path(os.environ["V"])
src = Path(__file__).parent
shots = root / "backs"
reels = root / "reels"
plan = json.loads((reels / "reels.json").read_text())
photos = json.loads((shots / "stills.json").read_text())
page = (final / "Perde-Sunum-v3.html").read_text()


def enc(f):
    return base64.b64encode(f.read_bytes()).decode()


def sub(x, y):
    global page
    assert page.count(x) == 1, x
    page = page.replace(x, y)


css = (src / "motion.css").read_text()
sub(
    '</head>\n<body>\n<svg aria-hidden="true" class="library"',
    "<style>" + css + '</style></head>\n<body>\n<svg aria-hidden="true" class="library"',
)
# İlk model katmanı, filmin ışıkları çekildikten sonra da sahnede kalır.
sub(
    "later(s, 3800 * (i + 1), () => b.click())",
    "later(s, (state.still ? 0 : s.id==='graf'?6000:s.id==='dagitim'?7500:0) + 3800 * (i + 1), () => b.click())",
)
sub("later(s, 10500,", "later(s, state.still?10500:18500,")
media = []
links = []
for clip in plan:
    old = clip["key"]
    if old in ("youtube", "zaman"):
        clip["key"] = {"youtube": "dagitim", "zaman": "sasrec"}[old]
        clip["kind"] = "signal"
    if old in ("demo", "acilis", "niyet"):
        clip["kind"] = "ending"
    clip["asset"] = old
    media.append(
        '<script type="application/octet-stream" id="footage-'
        + clip["key"]
        + '">'
        + enc(reels / (old + ".mp4"))
        + "</script>"
    )
    if clip["url"] not in [x[0] for x in links]:
        links.append((clip["url"], clip["credit"]))
names = {n: t for t, n in json.loads((Path(os.environ["W"]) / "films.json").read_text()).values()}
names[497] = "The Green Mile"


def art(match):
    h, key, body = match.groups()
    if key in photos:
        tmdb, *pics = photos[key]
        frames = "".join(
            '<i style="--delay:'
            + str(i * 8)
            + "s;--picture:url(data:image/jpeg;base64,"
            + enc(shots / file)
            + ')"></i>'
            for i, file in enumerate(pics)
        )
        kind = " duo" if len(pics) == 2 else ""
        body = '<div class="stillSet' + kind + '" aria-hidden="true">' + frames + "</div>" + body
        if key == "quiz":
            body += '<span class="credit">The Green Mile &nbsp; / &nbsp; TMDB</span>'
        if key == "youtube":
            body = body.replace(
                "The Matrix &nbsp; / &nbsp; TMDB", "The Matrix &nbsp; / &nbsp; TMDB &nbsp; · &nbsp; Canlı kod yağmuru"
            )
    return h + body + "</section>"


page = re.sub(r'(<section [^>]*?id="([^"]+)"[^>]*>)(.*?)</section>', art, page, flags=re.S)
extra = "<p><strong>Hareketli görüntüler</strong><br>Sessiz kesitler, süre ayarı, karartma ve döngü geçişleri. Film kareleri TMDB. Kod yağmuru sunumda canlı çizilir.</p>"
for url, credit in links + [
    ("https://mango.blender.org/sharing/", "Tears of Steel · Paylaşım bilgisi"),
    ("https://creativecommons.org/licenses/by/3.0/", "CC BY 3.0"),
    ("https://www.themoviedb.org/movie/497", "The Green Mile · TMDB"),
]:
    extra += '<p><a href="' + url + '" target="_blank" rel="noopener">' + credit + "</a></p>"
sub(
    'el("refs").onclick = () => panel("Kaynaklar ve katkılar", sources);',
    'el("refs").onclick = () => panel("Kaynaklar ve katkılar", '
    + json.dumps(extra, ensure_ascii=False)
    + " +sources);",
)
sub("  enter(s);\n", "  enter(s);\n  projection.show(s);\n  digitalRain();\n")
sub(
    "\ngo(0);\n</script>",
    "\nconst reels="
    + json.dumps(plan, ensure_ascii=False)
    + ";\n"
    + (src / "motion.js").read_text()
    + "\n"
    + (src / "matrix.js").read_text()
    + "\ngo(0);\n</script>",
)
sub('<script id="productHTML"', "".join(media) + '<script id="productHTML"')
sub(
    "<title>Perde | Hibrit öneri sisteminin mimarisi</title>",
    "<title>Perde · Sinema ve öneri algoritmaları · IV</title>",
)
out = final / "Perde-Sunum-v4.html"
out.write_text(page)
print(out, out.stat().st_size)
sections = re.findall(r'<section [^>]*?id="([^"]+)" data-name="([^"]+)"', page[: page.index("</main>")])
assert len(sections) == 40
lines = [
    "# Perde · Görüntü planı",
    "",
    "40 sahne ve 43 ileri komutu. Film araları yok. Oklar veya Page Down ile ilerleyin. M hareketi durdurur, F tam ekranı açar. 30, 33, 34 ve 35. sahnelerde yanıt bir ek ileri komutuyla açılır.",
    "",
    "|Sahne|Bölüm|Görüntü|",
    "|---|---|---|",
]
for j, (k, title) in enumerate(sections, 1):
    desc = []
    if k in photos:
        n, *pics = photos[k]
        desc.append(f"[{names[n]}](https://www.themoviedb.org/movie/{n}) · {len(pics)} kare")
    if k == "youtube":
        desc.append("Canlı kod yağmuru")
    for r in plan:
        if r["key"] == k:
            kind = {"loop": "döngü", "signal": "ışıklardan modele geçiş", "ending": "film karesine geçiş"}[r["kind"]]
            desc.append(f"[{r['label']}]({r['url']}) · {r['duration']} sn · {kind}")
    lines.append("|" + str(j).zfill(2) + "|" + title + "|" + (" + ".join(desc) or "V3 sahnesi korunur") + "|")
lines += (
    [
        "",
        "## Klip kaynakları",
        "",
        "Sadece video kullanıldı. Kesitler kısaltıldı, hız ve kararma ayarlandı. Film kareleri TMDB üzerinden alındı.",
    ]
    + ["- [" + credit + "](" + url + ")" for url, credit in links]
    + [
        "- [Tears of Steel kullanım bilgisi](https://mango.blender.org/sharing/) · [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)"
    ]
)
(final / "Perde-Goruntu-Plani-v4.md").write_text("\n".join(lines) + "\n")
