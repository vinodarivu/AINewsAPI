import { report, example } from "../portal/compare.ts";
import assert from "node:assert/strict";
const rows = Array.from({ length: 100 }, (_, i) =>
  ["pulse", "baseline"].map((side, s) => ({
    environment: "local synthetic test",
    id: String(i),
    claim: "rate",
    completeness: "detail",
    side,
    at: new Date(Date.UTC(2030, 0, 1 + i, 0, 0, 0, s * 100)).toISOString(),
    clock: "receipt",
    errorMs: 5,
    backfill: false,
    live: true,
    clockHealthy: true,
    availabilityBound: true,
    deliveryRecorded: true,
  })),
).flat();
// Constructed eligibility flags exercise the thresholds only. No report is emitted.
assert.equal(report(rows.slice(2)).series[0].leadMs, null);
const s = report(rows).series[0];
assert.deepEqual(s.leadMs, [100, 100, 100]);
assert.deepEqual(s.lowerMs, [90, 90, 90]);
assert.deepEqual(s.upperMs, [110, 110, 110]);
const short = rows.map((r, i) => ({ ...r, at: rows[i % 2].at }));
assert.equal(report(short).series[0].leadMs, null);
const uncertain = report(rows.map((r) => ({ ...r, errorMs: 100 })));
assert.equal(uncertain.series[0].indeterminate, 100);
assert.equal(uncertain.wins, 0);
const ambiguous = report([rows[0], rows[1], { ...rows[0], at: rows[3].at }]);
assert.deepEqual(ambiguous.ambiguousRows, [[1, 3, 2]]);
assert.equal(ambiguous.matched, 0);
assert.equal(report([rows[0], { ...rows[1], correction: true }]).matched, 0);
assert.equal(
  report([rows[0], { ...rows[1], completeness: "initial" }]).matched,
  0,
);
assert.equal(report([rows[0], { ...rows[1], clockHealthy: false }]).matched, 0);
assert.equal(report(example).series.length, 2);
assert(report(example).series.every((s) => !s.leadMs));
console.log("Comparison, uncertainty, review and evidence checks passed");
