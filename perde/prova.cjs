// Konuşmacının sunum sırasında ikinci bir ekrandan izleyebileceği basılabilir metin.
const fs = require("node:fs"),
  path = require("node:path"),
  { chromium } = require("playwright-core");
const site = path.resolve(__dirname, "../site");
const { talk, questions } = require(path.join(site, "perde/konusma.js"));
const names = [...fs.readFileSync(site + "/sunum.html", "utf8").matchAll(/data-name="(.*?)"/g)].map(
  (m) => m[1],
);
if (names.length !== talk.length) throw Error("Bölüm ve konuşma sayısı uyuşmuyor.");
let html =
  '<meta charset="utf-8"><title>Perde / Prova</title><style>' +
  fs.readFileSync(site + "/perde/fonts.css", "utf8") +
  `
@page{size:A4;margin:0}
*{box-sizing:border-box}
body{margin:0;color:#241b19;font:11.5pt/1.42 "DM Sans Variable";background:#fffaf2}
section{height:296.8mm;padding:15mm 18mm;break-after:page;position:relative}
header,footer{display:flex;align-items:center;justify-content:space-between}
header{border-bottom:1pt solid #ad5634;padding-bottom:4mm}
header b{font:italic 35pt/1 "Instrument Serif";color:#9d3823}
header span,footer{font-size:9pt;letter-spacing:1pt}
article{margin-top:7mm}
h2{margin:0 0 3mm;font-size:19pt;letter-spacing:-.7pt;line-height:1.2}
h2 span{color:#a23e24;font-size:13pt;margin-right:5mm}
p{margin:0}
aside{padding-left:3.5mm;border-left:2pt solid #e2875b;color:#77341f;font-size:11pt;margin-top:3mm}
small{color:#645551;font-size:9pt;display:block;margin-top:2.5mm}
.qa h2{font-size:14pt;margin-bottom:1.8mm}
.qa{margin-top:5mm}
footer{position:absolute;bottom:12mm;left:18mm;right:18mm;color:#734535;border-top:1px solid #d9c1b2;padding-top:3mm}
</style>`;
for (let i = 0; i < 10; i++) {
  html +=
    "<section><header><b>Perde</b><span>" +
    (i < 7 ? "KONUŞMA METNİ &nbsp; / &nbsp; 09 DK" : "SORU HAVUZU &nbsp; / &nbsp; 03 DK") +
    "</span></header>";
  if (i < 7) {
    talk.slice(i * 2, i * 2 + 2).forEach(([time, text, cue, source], j) => {
      html +=
        "<article><h2><span>" +
        time +
        "</span>" +
        names[i * 2 + j] +
        "</h2><p>" +
        text +
        "</p><aside>" +
        cue +
        "</aside><small>" +
        source +
        "</small></article>";
    });
  } else {
    questions.slice((i - 7) * 5, (i - 6) * 5).forEach(([q, a], j) => {
      html +=
        '<article class="qa"><h2><span>' +
        ((i - 7) * 5 + j + 1) +
        "</span>" +
        q +
        "</h2><p>" +
        a +
        "</p></article>";
    });
  }
  html +=
    "<footer>EBLG463 &nbsp; / &nbsp; GRUP 9<span>" +
    String(i + 1).padStart(2, "0") +
    " &nbsp; / &nbsp; 10</span></footer></section>";
}
(async () => {
  const b = await chromium.launch({ channel: "chrome" });
  try {
    const p = await b.newPage();
    await p.setContent(html);
    await p.emulateMedia({ media: "print" });
    await p.evaluate(() => document.fonts.ready);
    const gaps = await p.evaluate(() =>
      [...document.querySelectorAll("section")].map(
        (s) =>
          s.querySelector("footer").getBoundingClientRect().top -
          s.querySelector("article:last-of-type").getBoundingClientRect().bottom,
      ),
    );
    if (Math.min(...gaps) < 8) throw Error("Sayfa taşması " + gaps);
    await p.pdf({ path: process.argv[2], printBackground: true, preferCSSPageSize: true });
  } finally {
    await b.close();
  }
})();
