const { chromium } = require("playwright-core");
const { pathToFileURL } = require("node:url");
const path = require("node:path");
const fs = require("node:fs");
const assert = require("node:assert/strict");
const file = pathToFileURL(path.resolve(process.argv[2])).href;
const work = process.argv[3] || ".";
const dimensions = [
  [1366, 768],
  [390, 844],
  [320, 710],
  [768, 1024],
  [1280, 720],
  [1920, 1080],
  [1440, 900],
];
const round = (x) => Math.round(x * 10) / 10;
(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  const stats = [];
  try {
    for (const [width, height] of dimensions) {
      const normal = width === 1366;
      const page = await browser.newPage({
        viewport: { width, height },
        offline: true,
        reducedMotion: normal ? "no-preference" : "reduce",
      });
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      page.setDefaultTimeout(6500);
      const click = (sel) => page.locator(sel).first().click();
      const next = async (i) => {
        await page.evaluate((i) => go(i), i);
        await page.waitForFunction(
          (i) => current === i && Math.abs(sections[i].getBoundingClientRect().top) < 2,
          i,
        );
      };
      const t = performance.now();
      await page.goto(file);
      await page.evaluate(() => document.fonts.ready);
      const opened = performance.now() - t;
      assert.equal(await page.locator("section").count(), 10);
      assert.deepEqual(errors, []);
      const check = async () => {
        const visible = await page.evaluate(() => [
          document.documentElement.scrollWidth <= innerWidth,
          ...[...document.querySelectorAll(".inside, header,footer")].map(
            (n) => n.scrollWidth <= n.clientWidth + 2,
          ),
        ]);
        assert(visible.every(Boolean), JSON.stringify({ width, visible }));
      };
      await check();
      await click("#toc");
      await click('#drawer [data-jump="1"]');
      await page.waitForFunction(() => current === 1);
      if (normal) await page.waitForTimeout(650);
      await click("#fan button");
      assert.match(await page.locator("#filmCaption").textContent(), /Parazit/);
      await click("#notesBtn");
      await click("#qa");
      assert.equal(await page.locator("#drawerBody strong").count(), 15);
      await click("#close");
      await next(3);
      await page.locator("#common").focus();
      await page.keyboard.press("End");
      assert.equal(await page.locator("#pct").textContent(), "%90");
      await next(4);
      await click("#replay");
      assert.equal(await page.locator(".dots i").count(), 70);
      await next(5);
      await click("#neutral");
      assert.equal(await page.locator("#rank").textContent(), "19");
      await next(6);
      await click("#balance");
      assert.match(await page.locator("#ninth").textContent(), /Köpek Adası/);
      await next(7);
      for (const i of [1, 2, 3, 0]) {
        await page.locator(".tabs button").nth(i).click();
        assert.equal(await page.locator(".result").count(), 3);
        await check();
      }
      assert.match(await page.locator("#bars").textContent(), /56 \/ 209/);
      const ready = performance.now();
      await next(8);
      await page.waitForFunction(() => loaded);
      const warmed = performance.now() - ready;
      await click("#limits");
      await click("#close");
      await next(9);
      await click("#staticExample");
      assert.equal(await page.locator("#drawer li").count(), 10);
      await click("#close");
      const start = performance.now();
      await click("#launch");
      const f = page.frameLocator("#app");
      await f.locator("#movies .poster").first().waitFor({ state: "visible" });
      const transition = performance.now() - start;
      await f.locator("#example").click();
      assert.equal(await f.locator(".slot.filled").count(), 5);
      const frame = page.frames()[1];
      const resultTime = await frame.evaluate(async () => {
        const before = performance.now();
        document.querySelector("#discover").click();
        await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
        return performance.now() - before;
      });
      const demo = await frame.evaluate(() => [
        F[results[0].i].title,
        results[0].reason.rank,
        F[results[8].i].title,
        results[8].modelRank,
        results[9].modelRank,
        results.length,
        recentFilms.length,
      ]);
      assert.deepEqual(demo, ["Ucuz Roman", 19, "Köpek Adası", 49, 9, 10, 5]);
      await f.locator(".feature .reason").click();
      await f.locator(".signal summary").click();
      assert.match(await f.locator(".signal p").textContent(), /19\. sıraya/);
      await f.locator("#modal [data-action=close]").click();
      await f.locator(".poll button[data-action=vote]").first().click();
      assert.equal(await f.locator(".poll button[aria-pressed=true]").count(), 1);
      await f.locator(".poll button[data-action=vote]").first().click();
      assert(await frame.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await click("#back");
      assert(await page.locator("#cinema").isHidden());
      if (normal) {
        await click("#launch");
        page.once("dialog", (dialog) => dialog.accept());
        await click("#newSession");
        await page.waitForFunction(() => loaded && !cinema.hidden);
        await f.locator("#example").waitFor();
        assert.equal(await f.locator(".slot.filled").count(), 0);
        await click("#back");
        await page.keyboard.press("Home");
        await page.waitForFunction(() => current === 0);
      }
      assert.deepEqual(errors, []);
      stats.push({
        width,
        height,
        open: round(opened),
        warmWithScroll: round(warmed),
        toggle: round(transition),
        results: round(resultTime),
      });
      console.log(stats.at(-1));
      await page.close();
    }
    fs.writeFileSync(path.join(work, "sunum-olcum.json"), JSON.stringify(stats, null, 2));
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
