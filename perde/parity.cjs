const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
async function main() {
  const [html, work] = process.argv.slice(2);
  const [picks, expected] = JSON.parse(fs.readFileSync(path.join(work, "kontrol.json"), "utf8"));
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", (err) => errors.push(err.message));
    page.on("console", (msg) => {
      if (msg.type() === "error" && !msg.text().includes("net::")) console.log(msg.text());
    });
    await page.route("https://**/*", (route) => route.abort());
    const start = Date.now();
    await page.goto(pathToFileURL(path.resolve(html)).href);
    await page.waitForSelector("#movies .poster");
    const loaded = Date.now() - start;
    let same = 0,
      elapsed = 0;
    const diffs = [];
    for (let i = 0; i < picks.length; i += 250) {
      const batch = await page.evaluate(
        (rows) => {
          const start = performance.now();
          const out = rows.map((row) => rankFilms(row, []).map((c) => c.i));
          return { elapsed: performance.now() - start, out };
        },
        picks.slice(i, i + 250),
      );
      elapsed += batch.elapsed;
      batch.out.forEach((list, k) => {
        if (list.join() === expected[i + k].join()) same++;
        else if (diffs.length < 3) diffs.push({ index: i + k, list, ref: expected[i + k] });
      });
    }
    const summary = {
      profiles: picks.length,
      same,
      loaded_ms: loaded,
      mean_ms: elapsed / picks.length,
      errors,
      diffs,
    };
    console.log(summary);
    fs.writeFileSync(path.join(work, "tarayici.json"), JSON.stringify(summary, null, 2));
    assert.deepEqual(errors, []);
    assert.equal(same, picks.length);
  } finally {
    await browser.close();
  }
}
main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
