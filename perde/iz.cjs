/* Sunumun etkileşimli örneğini, tarayıcının gerçekten sıraladığı adaylardan üret. */
const { chromium } = require("playwright-core");
const { pathToFileURL } = require("node:url");
const fs = require("node:fs"),
  path = require("node:path");
(async () => {
  const b = await chromium.launch({ channel: "chrome" });
  try {
    const p = await b.newPage({ offline: true });
    await p.goto(pathToFileURL(path.resolve("site/Perde.html")).href);
    await p.waitForSelector("#movies .poster");
    const data = JSON.parse(fs.readFileSync(process.argv[2]));
    const sample = await p.evaluate((ids) => {
      let trace;
      const original = explainRanks;
      explainRanks = (pool, out) => {
        original(pool, out);
        const picks = featured.slice(1, 6).sort((a, b) => a - b);
        trace = pool.map((c) => ({
          name: F[c.i].title,
          x: c.x,
          source: +!!c.neural,
          parts: featured.slice(1, 6).map((i) => c.parts[picks.indexOf(i)]),
        }));
      };
      rankFilms(featured.slice(1, 6), []);
      if (F[280].title !== "Ucuz Roman" || featured.slice(1, 6).some((id, i) => id !== ids[i]))
        throw Error("Örnek eşleşmedi");
      const cosine = Object.fromEntries(
        ranker.vectors
          .filter((v) => v.key !== "genome")
          .map((v) => [
            v.key,
            featured.slice(1, 6).map((i) => dot(v, i, F.find((f) => f.title === "Ucuz Roman").i)),
          ]),
      );
      return { cosine, trace, names: ranker.names, trees: ranker.trees.slice(0, 5) };
    }, data.ids);

    if (sample.trace[0].name !== "Ucuz Roman" || sample.trace.length !== 70) throw Error("Örnek değişti");
    fs.writeFileSync("site/perde/iz.js", "const evidence=" + JSON.stringify({ ...data, ...sample }) + ";\n");
  } finally {
    await b.close();
  }
})();
