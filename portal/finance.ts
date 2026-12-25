// Retain nine places in the input. Products and per-GB division remain exact
// until the final display, including for less than one paise per request.
const scale = 1_000_000_000n;
const decimal = /^(?:\d{1,17}(?:\.\d{0,9})?|\.\d{1,9})$/;
const whole = /^\d{1,17}$/;
function units(value: string) {
  const [head, tail = ""] = value.split(".");
  return BigInt(head || "0") * scale + BigInt(tail.padEnd(9, "0"));
}
export function rupees(paise: bigint) {
  const v = paise < 0n ? -paise : paise;
  return (
    (paise < 0n ? "-" : "") +
    (v / 100n).toString() +
    "." +
    (v % 100n).toString().padStart(2, "0")
  );
}
export function fromCrore(value: string) {
  if (!decimal.test(value))
    throw Error(
      "Enter a nonnegative crore amount with up to nine decimal places.",
    );
  // 10 million rupees per crore = 10^9 paise.
  return rupees(units(value)).replace(/\.00$/, "");
}
const denominator = scale ** 3n;
function display(v: bigint) {
  const magnitude = v < 0n ? -v : v;
  const rounded = (magnitude * 100n + denominator / 2n) / denominator;
  return rupees(v < 0n ? -rounded : rounded);
}
export function scenario(values: string[], heavy: boolean) {
  if (
    values.length !== 16 ||
    values.some((x, i) => !([11, 14, 15].includes(i) ? whole : decimal).test(x))
  )
    return null;
  const [
    income,
    ingest,
    ops,
    rights,
    storage,
    fees,
    mins,
    minute,
    refund,
    free,
    compute,
    bytes,
    transfer,
    ai,
    median,
    high,
  ] = values.map(units);
  const fixed = (ingest + ops + rights + storage + free) * scale ** 2n;
  const perCall = (compute + ai) * scale ** 2n + bytes * transfer;
  const margin =
    (income - fees - refund) * scale ** 2n -
    mins * minute * scale -
    ((heavy ? high : median) / scale) * perCall;
  return {
    contribution: display(margin),
    breakEven:
      margin <= 0n ? null : ((fixed + margin - 1n) / margin).toString(),
    net: (count: string) =>
      whole.test(count) ? display(margin * BigInt(count) - fixed) : null,
  };
}
