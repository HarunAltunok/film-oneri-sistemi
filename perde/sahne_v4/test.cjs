const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { pathToFileURL } = require("node:url");
(async () => {
  const browser = await chromium.launch({
    channel: "chrome",
    args: ["--enable-unsafe-swiftshader"],
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 1366, height: 768 },
      offline: true,
    });
    const errors = [];
    page.on("pageerror", (e) => {
      errors.push(e.message);
      console.log(e.message.slice(0, 200));
    });
    page.setDefaultTimeout(13000);
    await page.goto(pathToFileURL(process.env.V + "/Perde-Sunum-v4.html").href);
    const snap = async (name) => {
      await page.screenshot({
        path: process.env.R + "/check-" + name + ".jpg",
        quality: 85,
      });
    };
    for (const k of [
      "acilis",
      "soru",
      "niyet",
      "youtube",
      "aglar",
      "kayit",
      "zaman",
      "puan",
      "graf",
      "sasrec",
      "egitim",
      "yol",
      "perm",
      "etki",
      "pop",
      "kesif",
      "dagitim",
      "quiz",
      "harita",
      "demo",
      "dongu",
      "son",
    ]) {
      await page.evaluate((k) => go(sections.indexOf(el(k))), k);
      const item = await page.evaluate(
        (k) => reels.find((r) => r.key === k),
        k,
      );
      if (item) {
        await page.waitForFunction(
          () =>
            document.querySelector("section.active video")?.currentTime > 0.18,
        );
        assert(await page.evaluate(() => one(".active video").muted));
      }
      await page.waitForTimeout(1050);
      console.log(
        k,
        await page.evaluate(() => [
          one(".active video")?.currentTime,
          one(".active .stillSet")?.children.length,
        ]),
      );
      await snap(k);
      if (k === "youtube") {
        await page.evaluate(() => {
          for (const a of document.getAnimations()) {
            if (a.animationName === "expose" || a.animationName === "rainMix")
              a.currentTime = 11000;
          }
        });
        await page.waitForTimeout(175);
        await snap("matrix");
      }
      if (item) {
        await page.evaluate(() => {
          const v = one(".active video");
          v.currentTime = v.duration - (v.loop ? 0.24 : 2.22);
        });
        if (item.kind === "signal") {
          await page.waitForSelector(".active .frameDust", {
            state: "attached",
          });
          await page.waitForTimeout(820);
          await snap("fx-" + k);
        }
        if (item.kind !== "loop") {
          await page.waitForFunction(() => !one(".active video"));
          await snap("end-" + k);
        } else {
          await page.waitForFunction(
            () => one(".active video")?.currentTime < 1.6,
          );
        }
      }
    }
    await page.keyboard.press("Home");
    await page.waitForSelector(".active.rolling");
    await page.keyboard.press("m");
    await page.waitForFunction(() => !one(".active video"));
    await page.keyboard.press("m");
    await page.waitForSelector(".active.rolling");
    assert.deepEqual(errors, []);
    console.log("OK");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
