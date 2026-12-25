import { scenario, fromCrore, rupees } from "../portal/finance.ts";
import assert from "node:assert/strict";
assert.equal(fromCrore("1000"), "10000000000");
assert.equal(fromCrore("1000.000000001"), "10000000000.01");
assert.equal(fromCrore("900719925.4740993"), "9007199254740993");
assert.equal(rupees(-12n), "-0.12");
for (const invalid of ["-1", "1e2", "", "0.0000000001"])
  assert.throws(() => fromCrore(invalid));
const costs = [
  "0.3",
  "2",
  "0",
  "0",
  "0",
  "0.1",
  "0",
  "0",
  "0",
  "0",
  "0.000000001",
  "10",
  "9",
  "0.000000009",
  "1000000",
  "3000000",
];
assert.equal(scenario(costs, false).contribution, "0.10");
assert.equal(scenario(costs, false).breakEven, "20");
assert.equal(scenario(costs, false).net("25"), "0.50");
assert.equal(scenario(costs, true).contribution, "-0.10");
assert.equal(scenario(costs, true).breakEven, null);
assert.equal(scenario(costs, true).net("1000"), "-102.00");
costs[14] = "1.5";
assert.equal(scenario(costs, false), null);
costs[14] = "";
assert.equal(scenario(costs, false), null);
console.log("Exact price, threshold, margin and break-even checks passed");
