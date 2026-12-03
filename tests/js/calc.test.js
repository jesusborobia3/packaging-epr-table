const test = require("node:test");
const assert = require("node:assert");
const C = require("../../site/calc.js");

const countries = [
  { country: "AT", name: "Austria", fee_status: "official", min_fee_eur: 90, fee_pro: "ARA", fee_year: 2026, rep_required: "yes", threshold_kg: 1500 },
  { country: "NL", name: "Netherlands", fee_status: "official", min_fee_eur: 0, fee_pro: "Verpact", fee_year: 2026, rep_required: "from 2026-08-12", threshold_kg: 50000 },
  { country: "ES", name: "Spain", fee_status: "no_public_price", min_fee_eur: null, rep_required: "from 2026-08-12", threshold_kg: null },
  { country: "DE", name: "Germany", fee_status: "official", min_fee_eur: 39, fee_pro: "Lizenzero", fee_year: 2026, rep_required: "from 2026-08-12", threshold_kg: 0 },
];

test("adds only official fees and lists the rest", () => {
  const r = C.calculate(countries, ["AT", "ES", "DE"], null);
  assert.strictEqual(r.total, 129);
  assert.deepStrictEqual(r.missing, ["ES"]);
  assert.deepStrictEqual(r.repNeeded, ["AT", "ES", "DE"]);
});

test("zero is an official fee, not a missing one", () => {
  const r = C.calculate(countries, ["NL"], null);
  assert.strictEqual(r.total, 0);
  assert.deepStrictEqual(r.missing, []);
});

test("threshold note never says exempt and ignores zero thresholds", () => {
  const r = C.calculate(countries, ["NL", "DE", "AT"], 2000);
  assert.match(r.rows[0].threshold, /Under the published threshold of 50,000/);
  assert.strictEqual(r.rows[1].threshold, null);
  assert.match(r.rows[2].threshold, /At or over/);
  r.rows.forEach((row) => assert.ok(!/exempt/i.test(row.threshold || "")));
});

test("unknown codes are ignored", () => {
  assert.strictEqual(C.calculate(countries, ["XX"], null).rows.length, 0);
});
