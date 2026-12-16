// Kendi sunum dosyasını internetsiz ve normal Chrome güvenlik ayarlarıyla çalıştırır.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const file = (name) =>
  pathToFileURL(path.join(process.env.V, name + "-v3.html")).href;
async function check() {
  const browser = await chromium.launch({
    channel: "chrome",
    headless: true,
    args: ["--enable-unsafe-swiftshader"],
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 1366, height: 768 },
      offline: true,
    });
    page.setDefaultTimeout(12500);
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(file("Perde-Sunum"));
    const key = (k) => page.keyboard.press(k);
    const id = () => page.evaluate(() => sections[current].id);
    assert.equal(await id(), "acilis");
    assert.deepEqual(
      await page.evaluate(() => [!!studio, sections.length, talk.length]),
      [true, 40, 40],
    );
    await key("n");
    assert.match(await page.locator("#drawerBody").innerText(), /Tam benlik/);
    await key("Escape");
    await key("b");
    assert.equal(await page.locator("#drawerBody button").count(), 40);
    await key("Escape");
    await key("PageDown");
    await page.waitForTimeout(1150);
    assert.equal(await id(), "soru");
    await key("Home");
    let steps = 0;
    while ((await id()) !== "son" && steps < 45) {
      const before = await id();
      if (before === "hibrit")
        assert.equal(await page.locator("#common").inputValue(), "24568");
      if (before === "yeni") {
        await page.waitForFunction(() => loaded);
        assert.match(await page.locator("#newPath").innerText(), /Vekil film/);
      }
      if (before === "degisim")
        assert.match(
          await page.locator("#compare").textContent(),
          /3 ortak film/,
        );
      if (before === "harita") {
        assert.equal(await page.locator("#themes details").count(), 3);
        await page.waitForTimeout(900);
        assert.equal(await page.evaluate(() => el("sky").width > 0), true);
      }
      await key("PageDown");
      steps++;
      if (before === (await id())) {
        assert(["kesif", "quiz", "degisim", "portre"].includes(before));
        await key("PageUp");
        assert.equal(await page.locator("section.active.shown").count(), 0);
        await key("PageDown");
        assert.equal(await page.locator("section.active.shown").count(), 1);
        await key("PageDown");
        steps++;
      }
    }
    assert.equal(steps, 43);
    assert.equal(await id(), "son");
    console.log(steps, "ilerleme, 4 tersine çevrilebilir açılım");
    await key("m");
    for (const [width, height] of [
      [1366, 768],
      [1920, 1080],
      [1024, 768],
    ]) {
      await page.setViewportSize({ width, height });
      for (let j = 0; j < 40; j++) {
        const problem = await page.evaluate((j) => {
          go(j);
          const s = sections[current];
          const fits = () =>
            s.scrollHeight <= s.clientHeight + 2 &&
            s.scrollWidth <= s.clientWidth + 2;
          if (!fits()) return s.id;
          if (s.classList.contains("reveal")) {
            advance(1);
            if (!fits()) return s.id + " shown";
          }
          return "";
        }, j);
        assert.equal(problem, "", width + " " + problem);
      }
      console.log(width, height, "40 sahne sığdı");
    }
    await key("d");
    await page.locator("#launch").click();
    const frame = page.frameLocator("#app");
    await frame.locator("#example").click();
    await frame.locator("#discover").click();
    await frame.getByText("Sinema portren · Keşif").click();
    assert.match(
      await page.locator("#drawerBody").innerText(),
      /Komşum Totoro/,
    );
    await page.locator("#drawerBody summary").first().click();
    assert.equal(
      await page.locator("#drawerBody details[open] .filmValue").count(),
      5,
    );
    await page.waitForFunction(() => el("ownMap").width > 0);
    await page.locator("#close").click();
    await page.evaluate(() => personal([13149, 11229, 2614, 4939, 14099], []));
    assert.match(await page.locator("#drawerBody").innerText(), /Vekil film/);
    await page.locator("#close").click();
    await page.locator("#back").click();
    await key("End");
    assert.equal(await id(), "son");
    await page.goto(file("Perde-Prova"));
    const lengths = [];
    for (let j = 1; j <= 4; j++) {
      await page.locator("select").selectOption({ index: j });
      lengths.push(await page.locator("article:visible").count());
    }
    console.log("Konuşmacı kartları", lengths);
    assert.equal(
      lengths.reduce((a, b) => a + b, 0),
      40,
    );
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}
check().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
