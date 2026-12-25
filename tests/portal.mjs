import { chromium } from "playwright";
import "./finance.mjs";
import "./comparison.mjs";
import { spawn, execFileSync } from "node:child_process";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
const url = "http://127.0.0.1:8874";
const delay = (n) => new Promise((r) => setTimeout(r, n));
const bench = process.argv.includes("--bench");
const proc = spawn(
  process.env.PYTHON || ".venv/Scripts/python.exe",
  ["-m", "tests.v2_server"],
  { stdio: "inherit" },
);
let b;
try {
  for (let i = 0; i < 60; i++) {
    if (proc.exitCode !== null) throw Error("Test server exited");
    if (
      await fetch(url + "/health")
        .then((r) => r.ok)
        .catch(() => false)
    )
      break;
    await delay(400);
  }
  b = await chromium.launch({
    channel: process.env.CHANNEL || "msedge",
    args: [
      "--disable-background-timer-throttling",
      "--disable-renderer-backgrounding",
      "--disable-backgrounding-occluded-windows",
    ],
  });
  const context = await b.newContext({
    viewport: { width: 1440, height: 960 },
  });
  const errors = [];
  const prep = async () => {
    const p =
      bench && context.pages().length
        ? await b.newPage({ storageState: await context.storageState() })
        : await context.newPage();
    p.setDefaultTimeout(8000);
    p.on("pageerror", (e) => errors.push(e.message));
    p.on("response", (r) => {
      if (r.status() >= 400 && r.status() !== 401)
        errors.push(r.status() + " " + new URL(r.url()).pathname);
    });
    await p.evaluate(() => {});
    await p.addInitScript(() => {
      window.samples = new Map();
      new MutationObserver((changes) => {
        for (const { target } of changes) {
          if (!target.id.startsWith("d-")) continue;
          const receipt = Date.parse(target.dataset.detail);
          window.samples.set(target.id, [
            Date.parse(target.dataset.dispatch) - receipt,
            +target.dataset.render - receipt,
          ]);
        }
      }).observe(document, {
        subtree: true,
        attributes: true,
        attributeFilter: ["data-render"],
      });
    });
    await p.goto(url);
    return p;
  };
  const p = await prep();
  const click = (name) => p.getByRole("button", { name, exact: true }).click();
  const see = (text) => p.getByText(text, { exact: true }).first().waitFor();
  await see("Open sandbox");
  await p.screenshot({ path: "reports/sandbox.png" });
  const start = Date.now();
  await click("Open sandbox");
  await see("₹1000 crore");
  await p.waitForSelector("[data-render]");
  const first = Date.now() - start;
  if (!bench) {
    await click("Correct to ₹950 cr");
    await see("₹950 crore");
    const corrected = Date.now() - start;
    await p
      .locator(".toast")
      .click()
      .catch(() => {});
    await p.screenshot({ path: "reports/portal.png", fullPage: true });
    await click("Inspector");
    await see("What changed");
    await p.locator('input[type="range"]').press("ArrowLeft");
    await see("₹1000 crore");
    await click("Subscriptions");
    await click("Preview");
    await see("Matched history");
    await click("Save rule");
    await see("Rail threshold");
    await click("Developer");
    await click("Issue test key");
    await p.getByRole("button", { name: /Run request/ }).click();
    await p
      .getByText(/elapsed_ms/)
      .first()
      .waitFor();
    await click("Usage & billing");
    await click("Simulate Team");
    await see("Team · active");
    await click("Workspace");
    await click("Add local receiver");
    await click("test");
    await p
      .getByText(/accepted/)
      .first()
      .waitFor();
    await click("Evidence lab");
    await see("Fictional example");
    await click("Decision wire");
    await p.setViewportSize({ width: 390, height: 844 });
    await p.screenshot({ path: "reports/portal-mobile.png", fullPage: true });
    assert(await p.evaluate(() => document.body.scrollWidth <= innerWidth));
    console.log({ first, corrected, errors });
    assert.deepEqual(errors, []);
    execFileSync(
      process.env.PYTHON || ".venv/Scripts/python.exe",
      ["-m", "tests.journey"],
      { stdio: "inherit", timeout: 20000 },
    );
    execFileSync(process.execPath, ["tests/journey.mjs"], {
      stdio: "inherit",
      timeout: 20000,
    });
    execFileSync(
      process.env.PYTHON || ".venv/Scripts/python.exe",
      ["-m", "tests.stream_recovery"],
      { stdio: "inherit", timeout: 30000 },
    );
    fs.writeFileSync(
      "reports/portal-test.json",
      JSON.stringify(
        {
          automated: true,
          at: new Date(),
          firstVisibleMs: first,
          correctionVisibleMs: corrected,
          errors,
        },
        null,
        2,
      ),
    );
  } else {
    const pages = [p, ...(await Promise.all(Array.from({ length: 4 }, prep)))];
    await Promise.all(
      pages.map((page) => page.waitForSelector("[data-render]")),
    );
    await Promise.all(
      pages.map((page) => page.evaluate(() => window.samples.clear())),
    );
    const n = Number(process.env.N || 1000);
    const stats = await (
      await context.request.post(url + "/v2/test/replay?n=" + n, {
        timeout: 220000,
      })
    ).json();
    await delay(5000);
    const groups = await Promise.all(
      pages.map((page) => page.evaluate(() => [...window.samples.values()])),
    );
    const summary = (a) => {
      a.sort((x, y) => x - y);
      return Object.fromEntries(
        [50, 95, 99].map((q) => [
          "p" + q,
          a[Math.ceil((a.length * q) / 100) - 1] ?? null,
        ]),
      );
    };
    const result = {
      mode: "Synthetic HTTP index and details, PIB parser, demo decisions, FULL SQLite, policy + customer SSE, React DOM double frame, five Edge contexts / one org",
      at: new Date(),
      cpu: os.cpus()[0].model,
      n,
      elapsed: stats.elapsed,
      uniqueRenders: groups.map((a) => a.length),
      errors,
      fetchMs: summary(stats.samples.map((d) => d[0])),
      indexCheckMs: summary(stats.samples.map((d) => d[2])),
      parseToCommitMs: summary(stats.samples.map((d) => d[1])),
      dispatchMs: summary(groups.flat().map((d) => d[0])),
      renderMs: summary(groups.flat().map((d) => d[1])),
      includingInitialApproval: await (
        await context.request.get(url + "/v2/test/stats")
      ).json(),
    };
    console.log(result);
    fs.writeFileSync(
      "reports/gateway-" + n + ".json",
      JSON.stringify(result, null, 2),
    );
    if (errors.length || groups.some((g) => g.length !== n))
      process.exitCode = 1;
  }
} finally {
  await b?.close();
  if (proc.exitCode === null)
    await fetch(url + "/test/end", { method: "POST" }).catch(() => {});
}
