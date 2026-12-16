const { chromium } = require("playwright-core"),
  fs = require("node:fs"),
  { pathToFileURL } = require("node:url");
const dir = process.env.R + "/screencast";
fs.mkdirSync(dir, { recursive: true });
(async () => {
  const browser = await chromium.launch({
    channel: "chrome",
    args: ["--enable-unsafe-swiftshader"],
  });
  try {
    const page = await browser.newPage({
      offline: true,
      viewport: { width: 1280, height: 720 },
    });
    await page.goto(pathToFileURL(process.env.V + "/Perde-Sunum-v4.html").href);
    await page.waitForSelector(".active.rolling");
    const client = await page.context().newCDPSession(page);
    const shots = [];
    client.on("Page.screencastFrame", ({ data, sessionId, metadata }) => {
      client.send("Page.screencastFrameAck", { sessionId }).catch(() => {});
      const jpg = "p" + String(shots.length).padStart(5, "0") + ".jpg";
      fs.writeFileSync(dir + "/" + jpg, Buffer.from(data, "base64"));
      shots.push([jpg, metadata.timestamp]);
    });
    await client.send("Page.startScreencast", {
      format: "jpeg",
      quality: 88,
      everyNthFrame: 1,
      maxWidth: 1280,
      maxHeight: 720,
    });
    await page.waitForTimeout(3000);
    for (const [id, t] of [
      ["youtube", 5100],
      ["graf", 8900],
      ["son", 10400],
    ]) {
      await page.evaluate((id) => go(sections.indexOf(el(id))), id);
      await page.waitForTimeout(t);
    }
    await client.send("Page.stopScreencast");
    fs.writeFileSync(
      dir + "/list.txt",
      shots
        .map(
          ([p, t], i) =>
            "file " +
            p +
            "\nduration " +
            (i === shots.length - 1
              ? 0.7
              : Math.min(0.6, shots[i + 1][1] - t)
            ).toFixed(4),
        )
        .join("\n") +
        "\nfile " +
        shots.at(-1)[0] +
        "\n",
    );
    console.log(shots.length);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
