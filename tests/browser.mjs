import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const b = await chromium.launch({ channel: process.env.CHANNEL || "msedge" });
const url = process.env.WIRE_URL || "http://127.0.0.1:8765";
const errors = [];
try {
  const p = await b.newPage({ viewport: { width: 1440, height: 960 } });
  p.setDefaultTimeout(7000);
  p.on("pageerror", (e) => {
    console.error(e.message);
    errors.push(e.message);
  });
  p.on("response", (r) => {
    if (r.status() >= 400) errors.push(r.status() + " " + r.url());
  });
  fs.mkdirSync("reports", { recursive: true });
  await p.goto(url);
  await p.waitForSelector(".row");
  await p.waitForSelector(".ref");
  await p.evaluate(() => document.fonts.ready);
  const shot = async (name) =>
    p.screenshot({ path: "reports/" + name + ".png" });
  await shot("wire");
  console.log(
    "Desktop:",
    await p.locator(".row").count(),
    await p.locator(".row").first().innerText(),
  );
  await p.getByLabel("Search news").fill("Auction");
  assert.match(await p.locator(".row").first().innerText(), /auction/i);
  await p.getByLabel("Clear search").click();
  await p.getByLabel("All regions").selectOption("United States");
  await p.waitForSelector(".row .US");
  await p.getByText("Reset", { exact: true }).click();
  await p.locator(".row").nth(1).locator(".rowmain").click();
  await p.getByLabel("Pause wire").click();
  await p.getByLabel("Resume wire").click();
  await p.locator(".row").first().locator(".icon").click();
  await p.locator(".row").first().locator(".icon").click();
  for (let i = 1; i < 8; i++) {
    await p.locator("nav >button").nth(i).click();
    await p.waitForTimeout(180);
    console.log(await p.locator("h1").innerText());
    if (i === 2) await p.getByText("24 hours", { exact: true }).click();
    if (i === 5) await p.waitForSelector(".cal");
    if (i === 6) await p.waitForSelector(".expanded .ref");
    if (i === 7) await p.waitForSelector("summary");
    await shot("screen" + (i + 1));
  }
  await p.locator("nav>button").first().click();
  for (const [width, height] of [
    [1280, 760],
    [390, 844],
  ]) {
    await p.setViewportSize({ width, height });
    await p.waitForTimeout(250);
    await shot("wire-" + width);
    assert(
      await p.locator("body").evaluate((e) => e.scrollWidth <= innerWidth),
    );
  }
  await p.locator(".rowmain").first().click();
  await p.waitForSelector(".panel.opened");
  await shot("mobile-story");
  await p.getByLabel("Close details").click();
  await p.getByLabel("Navigation").click();
  await p.locator("nav>button").nth(7).click();
  await p.waitForSelector("summary");
  if (url === "http://127.0.0.1:8765" && fs.existsSync("data/operator.key")) {
    await p.getByRole("button", { name: "Unlock", exact: true }).click();
    await p
      .getByLabel("Operator key")
      .fill(fs.readFileSync("data/operator.key", "utf8").trim());
    await p.locator(".dialog .primary").click();
    await p.waitForSelector(".stats");
    await p.locator("summary").first().click();
    await p
      .getByText(/detection_ms/)
      .first()
      .waitFor();
    await p.getByLabel("Alerts", { exact: true }).click();
    await p.getByText("New alert", { exact: true }).click();
    await p.locator(".dialog input").first().waitFor();
    await p.keyboard.press("Escape");
  }
  assert.deepEqual(errors, []);
  console.log("Browser smoke checks passed");
} finally {
  await b.close();
}
