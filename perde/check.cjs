const { chromium } = require("playwright-core"),
  assert = require("node:assert/strict"),
  fs = require("node:fs");
(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  const errors = [];
  try {
    for (const [width, height] of [
      [1365, 868],
      [390, 844],
      [320, 710],
      [768, 950],
    ]) {
      let page = await browser.newPage({ viewport: { width, height } });
      page.on("pageerror", (e) => errors.push(e.message));
      page.setDefaultTimeout(20000);
      const click = async (s) => page.locator(s).first().click();
      const action = async (name) => click('[data-action="' + name + '"]:visible');
      const checkWidth = async () =>
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      const snap = async (name) => {
        await page.waitForTimeout(450);
        await page.screenshot({ path: name + width + ".jpg", quality: 87 });
      };
      if (width !== 1365 || process.env.OFFLINE)
        await page.route("https://image.tmdb.org/**", (route) => route.abort());
      await page.goto(
        require("url").pathToFileURL(require("path").resolve(process.argv[2] || "Perde.html")).href,
      );
      await page.waitForSelector("#movies .poster");
      await checkWidth();
      await action("allgenres");
      await click('#modal [data-id="19"]');
      await action("how");
      await action("close");
      await action("next");
      await action("scene");
      await action("close");
      await click('[data-action=genre][data-id="1"]');
      await action("shuffle");
      await action("more");
      assert.equal(await page.locator("#movies .poster").count(), 84);
      await click('[data-action=genre][data-id="0"]');
      await page.locator("#q").fill("CagannX");
      assert.equal(await page.locator("#movies .poster").count(), 0);
      await action("clear");
      await page.locator("#q").fill("Christopher Nolan");
      assert((await page.locator("#movies .poster").count()) > 5);
      await page.locator("#q").fill("Yildizlararasi");
      await click("#movies .poster");
      for (let id of [9951, 9790, 8523, 9077]) {
        let name = await page.evaluate((i) => F[i].title, id);
        await page.locator("#q").fill(name);
        await click('#movies .poster[data-id="' + id + '"]');
      }
      assert.equal(await page.locator(".slot.filled").count(), 5);
      await click('#movies .poster[data-id="764"]');
      await page.waitForSelector("dialog [data-action=swap]");
      await action("close");
      await page.evaluate(() => scrollTo(0, 0));
      await checkWidth();
      await snap("picked");
      await action("results");
      await checkWidth();
      await snap("results");
      let lists = await page.evaluate(() => results.map((f) => f.i));
      console.log(width, lists);
      assert.equal(new Set(lists).size, 10);
      assert(await page.evaluate(() => results.every((r) => Number.isFinite(r.lambda))));
      assert.deepEqual(
        await page.evaluate(() => rankFilms([...choices].reverse(), seen).map((r) => r.i)),
        lists,
      );
      assert(!lists.some((i) => [11239, 9951, 9790, 8523, 9077].includes(i)));
      await click(".feature .reason");
      await page.waitForSelector(".matches");
      await click(".signal summary");
      assert(await page.locator(".signal p").isVisible());
      assert.match(await page.locator(".signal p").textContent(), /sıra/);
      await snap("why");
      await click("#modal [data-action=save]");
      await click("#modal [data-action=seen]");
      assert(!(await page.evaluate(() => results.map((f) => f.i))).includes(lists[0]));
      await action("undo");
      assert.deepEqual(await page.evaluate(() => results.map((f) => f.i)), lists);
      const recent = await page.evaluate(() => recentFilms.map((c) => c.i));
      assert.equal(recent.length, 5);
      assert.equal(new Set([...lists, ...recent]).size, 15);
      assert(
        await page.evaluate(() => recentFilms.every((c) => F[c.i].year >= 2020 && choices.includes(c.match))),
      );
      await page.locator(".poll").scrollIntoViewIfNeeded();
      await snap("pilot");
      await click(".recent .poster");
      assert.match(await page.locator(".matches").textContent(), /tahmin/);
      await click("#modal [data-action=seen]");
      assert(!(await page.evaluate(() => recentFilms.map((c) => c.i))).includes(recent[0]));
      await action("undo");
      assert.deepEqual(await page.evaluate(() => recentFilms.map((c) => c.i)), recent);
      await click('[data-action=vote][data-id="0"]');
      await click('[data-action=vote][data-id="2"]');
      assert.equal(await page.evaluate(() => voteTotals().lists), 1);
      await action("votes");
      const [download] = await Promise.all([page.waitForEvent("download"), action("exportVotes")]);
      const exported = JSON.parse(fs.readFileSync(await download.path(), "utf8"));
      assert.deepEqual(exported, {
        version: "perde-50-20-v1",
        lists: 1,
        sasrec: [0, 0, 1],
        knn: [0, 0, 0],
        options: ["Evet", "Kararsızım", "Hayır"],
      });
      await action("close");
      await action("library");
      await click("[data-action=fromList]");
      await action("close");
      await page.reload();
      await page.waitForSelector(".slot.filled");
      assert.equal(await page.locator(".slot.filled").count(), 5);
      assert.equal(await page.locator("#nSaved").textContent(), "1");
      await action("results");
      assert.equal(await page.locator("[data-action=vote][aria-pressed=true]").textContent(), "Hayır");
      await action("votes");
      await action("clearVotes");
      assert.equal(await page.evaluate(() => localStorage.getItem(ballotKey)), null);
      await action("undo");
      assert.equal(await page.evaluate(() => voteTotals().lists), 1);
      await click('[data-action=vote][data-id="2"]');
      assert.equal(await page.evaluate(() => voteTotals().lists), 0);
      await action("home");
      await click('#movies .poster[data-id="764"]');
      await action("swap");
      assert(await page.evaluate(() => choices.includes(764)));
      await action("reset");
      assert(await page.locator("#discover").isDisabled());
      await action("undo");
      assert.equal(await page.locator(".slot.filled").count(), 5);
      await checkWidth();
      if (width === 1365) {
        const simulated = await page.evaluate(() => {
          let seed = 123456;
          const rand = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
          const res = [];
          for (let j = 0; j < 200; j++) {
            const picks = new Set();
            while (picks.size < 5) picks.add(Math.floor(rand() * F.length));
            const list = rankFilms([...picks], []).map((m) => m.i);
            res.push([[...picks], list]);
          }
          const mixed = [14099, 11239, 9951, 9790, 8523];
          const alternate = rankFilms(mixed, []);
          if (alternate.some((c) => c.lambda !== undefined)) throw Error("Yeni film yolu");
          res.push([mixed, alternate.map((c) => c.i)]);
          const fresh = [14099, 13172, 13173, 13174, 13175];
          for (const input of [fresh, mixed]) {
            const main = rankFilms(input, []);
            const all = rankRecent(input, [], main);
            if (
              main.some((c) => c.lambda !== undefined) ||
              all.length !== 5 ||
              new Set([...input, ...main.map((c) => c.i), ...all.map((c) => c.i)]).size !== 20
            )
              throw Error("Yeni film çakışması");
            res.push([input, main.map((c) => c.i)]);
          }
          const cold = Array.from({ length: F.length }, (_, i) => i)
            .filter((i) => offset[i] == offset[i + 1])
            .slice(0, 5);
          res.push([cold, rankFilms(cold, []).map((m) => m.i)]);
          return res;
        });
        for (let [p, list] of simulated) {
          assert.equal(new Set(list).size, 10);
          assert(!p.some((i) => list.includes(i)));
        }
        fs.writeFileSync("simulate.json", JSON.stringify(simulated));
      }
      await page.close();
    }
    assert.deepEqual(errors, []);
    console.log("OK");
  } finally {
    console.log(errors);
    await browser.close();
  }
})().catch((e) => {
  console.log(e);
  process.exit(1);
});
