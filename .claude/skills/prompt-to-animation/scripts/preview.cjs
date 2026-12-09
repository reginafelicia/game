#!/usr/bin/env node
// Play a generated animation headlessly and capture screenshots + console errors.
// Usage: node preview.cjs <animation.html> <out-dir> [shots=4] [interval-ms=1800]
// Headless browsers have no TTS voices, so the page plays in timed (silent) mode.
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");

(async () => {
  const [file, outDir = "preview", shots = "4", gap = "1800"] = process.argv.slice(2);
  if (!file) { console.error("usage: node preview.cjs <animation.html> <out-dir> [shots] [interval-ms]"); process.exit(2); }
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
  await page.goto("file://" + path.resolve(file));
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(outDir, "00-start.png") });
  await page.click("#bigplay");
  for (let i = 1; i <= +shots; i++) {
    await page.waitForTimeout(+gap);
    await page.locator("#stage").screenshot({ path: path.join(outDir, `${String(i).padStart(2, "0")}-stage.png`) });
  }
  const state = await page.evaluate(() => window.PTA && window.PTA.state);
  console.log(JSON.stringify({ errors, state }, null, 2));
  await browser.close();
  process.exit(errors.length ? 1 : 0);
})();
