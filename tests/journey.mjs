import { Pulsewire } from "../sdk/pulsewire.ts";
import { report, example } from "../portal/compare.ts";
import assert from "node:assert/strict";
import fs from "node:fs";
const base = "http://127.0.0.1:8874";
const start = performance.now();
const created = await fetch(base + "/v2/sandbox", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: "{}",
});
const headers = {
  Cookie: created.headers.get("set-cookie").split(";")[0],
  "Content-Type": "application/json",
};
const { token } = await (
  await fetch(base + "/v2/keys", { method: "POST", headers, body: "{}" })
).json();
let saved = "";
const p = new Pulsewire(token, base, "", (v) => (saved = v));
const q = "?subject=rail&stage=approved&min_inclusive=10000000000";
const page = await p.request("events" + q);
const first = Math.round(performance.now() - start);
assert.equal(page.items[0].amount.source_value, "1000");
await p.request("subscriptions", {
  name: "Overlap",
  filter: { subject: ["rail"] },
});
p.checkpoint(page.watermark);
await fetch(base + "/v2/sandbox/correction", { method: "POST", headers });
await p.listen(
  async (m) => {
    assert.equal(m.event.amount.source_value, "950");
    assert(!m.billable);
    assert.equal(
      (await p.request("deliveries/" + m.delivery_id)).event.kind,
      "correction",
    );
    await p.request("deliveries/" + m.delivery_id + "/ack", {});
    assert.equal(
      (await p.request("corrections"))[0].delivery_id,
      m.delivery_id,
    );
  },
  q,
  1,
);
assert(saved !== page.watermark);
const a = await p.request("usage");
assert(a.rest === 1 && a.push === 1 && !a.actual_paise);
const result = {
  automated: true,
  language: "TypeScript",
  first_ms: first,
  complete_ms: Math.round(performance.now() - start),
  push: a.push,
  rest: a.rest,
};
console.log(result);
fs.writeFileSync("reports/sdk-ts.json", JSON.stringify(result, null, 2));
const stats = report(example);
for (const k of [
  "wins",
  "losses",
  "ties",
  "pulseMiss",
  "baselineMiss",
  "duplicates",
])
  assert.equal(stats[k], 1);
