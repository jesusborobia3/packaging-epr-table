// Pure calculator logic. Works in the browser (window.EprCalc) and in Node (tests).
(function (root) {
  "use strict";

  function fmtEur(n) {
    if (n === null || n === undefined) return "";
    return (Math.round(n * 100) / 100).toLocaleString("en-GB") + " €";
  }

  // countries: array of site.json summaries. selected: array of ISO codes.
  // kg: optional packaging kg per year that you ship to each country (null if unknown).
  function calculate(countries, selected, kg) {
    var byCode = {};
    countries.forEach(function (c) { byCode[c.country] = c; });
    var rows = [];
    var total = 0;
    var missing = [];
    var repNeeded = [];
    selected.forEach(function (code) {
      var c = byCode[code];
      if (!c) return;
      var row = {
        country: c.country,
        name: c.name,
        fee: c.fee_status === "official" ? c.min_fee_eur : null,
        fee_status: c.fee_status,
        pro: c.fee_pro,
        year: c.fee_year,
        vat: c.fee_vat,
        source: c.fee_source,
        rep: c.rep_required,
        rep_label: c.rep_label,
        threshold: null,
      };
      if (row.fee !== null) total += row.fee; else missing.push(c.country);
      if (c.rep_required === "yes" || c.rep_required === "from 2026-08-12") repNeeded.push(c.country);
      if (typeof kg === "number" && kg >= 0 && typeof c.threshold_kg === "number" && c.threshold_kg > 0) {
        row.threshold = kg < c.threshold_kg
          ? "Under the published threshold of " + c.threshold_kg.toLocaleString("en-GB") + " kg/year. Read the conditions."
          : "At or over the published threshold of " + c.threshold_kg.toLocaleString("en-GB") + " kg/year.";
      }
      rows.push(row);
    });
    return { rows: rows, total: total, missing: missing, repNeeded: repNeeded };
  }

  var api = { calculate: calculate, fmtEur: fmtEur };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.EprCalc = api;
})(this);
