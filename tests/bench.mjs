import { chromium } from "playwright";
import { spawn } from "node:child_process";
import os from "node:os";
import fs from "node:fs";
const proc = spawn(
  process.env.PYTHON ||
    (process.platform == "win32" ? ".venv/Scripts/python.exe" : "python"),
  ["-m", "tests.replay"],
  { stdio: "inherit" },
);
const url = "http://127.0.0.1:8873";
let b;
try {
  for (let i = 0; i < 60; i++) {
    if (
      await fetch(url + "/health/live")
        .then((r) => r.json())
        .then((d) => d.demo)
        .catch(() => false)
    )
      break;
    await new Promise((r) => setTimeout(r, 500));
  }
  b = await chromium.launch({
    channel: process.env.CHANNEL || "msedge",
    args: [
      "--disable-background-timer-throttling",
      "--disable-renderer-backgrounding",
      "--disable-backgrounding-occluded-windows",
    ],
  });
  const pages = await Promise.all(
    Array.from({ length: 5 }, async () => {
      const p = await b.newPage();
      await p.goto(url + "/health/live");
      await p.evaluate(async () => {
        document.body.innerHTML =
          "<b>DEMO · isolated SSE replay</b><main></main>";
        window.results = [];
        let s = new EventSource("/v1/stream");
        s.onmessage = (e) => {
          const d = JSON.parse(e.data),
            node = document.createElement("p"),
            m = document.querySelector("main");
          node.innerText = d.headline;
          m.prepend(node);
          if (m.children.length > 50) m.lastChild.remove();
          const receipt = Date.parse(d.fetched_at);
          requestAnimationFrame(() =>
            requestAnimationFrame(() =>
              window.results.push([
                +e.lastEventId,
                Date.parse(d.dispatched_at) - receipt,
                Date.now() - receipt,
              ]),
            ),
          );
        };
        await new Promise((r) => (s.onopen = r));
      });
      return p;
    }),
  );
  const stats = await fetch(url + "/bench", {
    method: "POST",
    signal: AbortSignal.timeout(160000),
  }).then((r) => r.json());
  await new Promise((r) => setTimeout(r, 2500));
  const rows = await Promise.all(
    pages.map((p) => p.evaluate(() => window.results)),
  );
  function summary(i) {
    let a = rows
      .flat()
      .map((r) => r[i])
      .sort((x, y) => x - y);
    return Object.fromEntries(
      [50, 95, 99].map((n) => [
        "p" + n,
        a[Math.ceil((n * a.length) / 100) - 1],
      ]),
    );
  }
  const result = {
    type: "Synthetic replay, 10 events/s, five Edge pages, 50-row DOM clients, double animation frame",
    at: new Date(),
    cpu: os.cpus()[0].model,
    platform: os.platform(),
    ramGB: Math.round(os.totalmem() / 2 ** 30),
    ...stats,
    received: rows.map((a) => a.length),
    unique: rows.map((a) => new Set(a.map((r) => r[0])).size),
    receiptToDispatchMS: summary(1),
    receiptToRenderMS: summary(2),
  };
  console.log(result);
  fs.mkdirSync("reports", { recursive: true });
  fs.writeFileSync("reports/replay-v2-baseline.json", JSON.stringify(result, null, 2));
  if ([...result.unique, ...result.received].some((n) => n !== 1000))
    process.exitCode = 1;
} finally {
  await b?.close();
  proc.kill();
}
