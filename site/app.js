(function () {
  "use strict";
  var C = window.EprCalc;
  var countries = [];

  function el(tag, attrs, children) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === "text") e.textContent = attrs[k]; else e.setAttribute(k, attrs[k]);
    });
    (children || []).forEach(function (c) {
      if (c === null || c === undefined) return;
      e.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    });
    return e;
  }
  function link(url, text) { return url ? el("a", { href: url, rel: "noopener", text: text || url }) : null; }

  function feeCell(c) {
    if (c.fee_status === "official") {
      var t = C.fmtEur(c.min_fee_eur) + " / year, " + c.fee_pro + " (" + c.fee_year + (c.fee_vat === "excluded" ? ", excl. VAT" : "") + ")";
      var kids = [el("span", { "class": "tag official", text: "official" }), " ", link(c.fee_source, t)];
      if (c.flat_fee_eur !== null && c.flat_fee_eur !== c.min_fee_eur) {
        kids.push(el("div", { "class": "muted", text: "Flat fee " + C.fmtEur(c.flat_fee_eur) + (c.flat_fee_condition ? " if " + c.flat_fee_condition : "") }));
      }
      return kids;
    }
    if (c.fee_status === "no_public_price") {
      return [el("span", { "class": "tag", text: "no public price" }), " ",
        c.pros.map(function (p) { return p.name; }).join(", ")];
    }
    return [el("span", { "class": "tag", text: "not checked yet" })];
  }

  function thresholdText(c) {
    if (c.threshold_kg === 0) return "None";
    var parts = [];
    if (c.threshold_kg) parts.push(c.threshold_kg.toLocaleString("en-GB") + " kg/year");
    if (c.threshold_units) parts.push(c.threshold_units.toLocaleString("en-GB") + " units/year");
    if (c.threshold_until) parts.push("until " + c.threshold_until);
    return parts.length ? parts.join(", ") : (c.threshold_note || "");
  }

  function renderTable() {
    var f = document.getElementById("filter").value;
    var q = document.getElementById("q").value.trim().toLowerCase();
    var body = document.getElementById("rows");
    body.textContent = "";
    countries.forEach(function (c) {
      if (f !== "all" && c.fee_status !== f) return;
      var hay = (c.name + " " + c.country + " " + c.pros.map(function (p) { return p.name; }).join(" ")).toLowerCase();
      if (q && hay.indexOf(q) === -1) return;
      body.appendChild(el("tr", { id: c.country.toLowerCase() }, [
        el("td", {}, [el("a", { href: "#d-" + c.country.toLowerCase(), text: c.name }),
          c.coverage === "skeleton" ? el("div", { "class": "muted", text: "skeleton" }) : null]),
        el("td", {}, feeCell(c)),
        el("td", {}, [link(c.rep_source, c.rep_label)]),
        el("td", { text: thresholdText(c) }),
        el("td", {}, [c.register_url ? link(c.register_url, c.register_name || "register") : el("span", { "class": "muted", text: "not checked yet" })]),
        el("td", { text: c.updated })
      ]));
    });
  }

  function renderDetails() {
    var box = document.getElementById("details");
    box.appendChild(el("h2", { text: "Notes and sources per country" }));
    countries.forEach(function (c) {
      var kids = [el("summary", { text: c.name + " (" + c.country + ")" })];
      if (c.register_name) kids.push(el("p", {}, ["Register: ", link(c.register_url, c.register_name),
        c.register_fee_eur === 0 ? " (free)" : null]));
      if (c.rep_note) kids.push(el("p", { text: "Representative: " + c.rep_note }));
      if (c.threshold_note) kids.push(el("p", { text: "Threshold: " + c.threshold_note }));
      if (c.pros.length) kids.push(el("ul", {}, c.pros.map(function (p) {
        return el("li", {}, [link(p.url, p.name),
          p.min_fee_eur !== null && p.min_fee_eur !== undefined ? ": " + C.fmtEur(p.min_fee_eur) + " (" + p.year + ")" : ": no public price",
          p.note ? " · " + p.note : null]);
      })));
      if (c.unconfirmed.length) {
        kids.push(el("p", { "class": "muted", text: "Claims from consultancies, not confirmed by an official source:" }));
        kids.push(el("ul", {}, c.unconfirmed.map(function (u) { return el("li", { "class": "muted" }, [u.claim + " ", link(u.source, "(source)")]); })));
      }
      if (c.gaps.length) kids.push(el("p", { "class": "muted", text: "Missing: " + c.gaps.join(" · ") }));
      box.appendChild(el("details", { id: "d-" + c.country.toLowerCase() }, kids));
    });
  }

  function selected() {
    return Array.prototype.map.call(document.querySelectorAll("#picker input:checked"), function (i) { return i.value; });
  }

  function renderResult() {
    var kgRaw = document.getElementById("kg").value;
    var kg = kgRaw === "" ? null : Number(kgRaw);
    var r = C.calculate(countries, selected(), kg);
    var box = document.getElementById("result");
    box.textContent = "";
    if (!r.rows.length) { box.appendChild(el("p", { "class": "muted", text: "No country selected." })); return; }
    box.appendChild(el("p", { "class": "total", text: "Published minimum fees: " + C.fmtEur(r.total) + " / year" }));
    if (r.missing.length) box.appendChild(el("p", { text: "Not in the total (no official price): " + r.missing.join(", ") + ". The real cost is higher." }));
    if (r.repNeeded.length) box.appendChild(el("p", { text: "Authorised representative needed if you are not established there: " + r.repNeeded.join(", ") + ". Its cost is not included." }));
    box.appendChild(el("ul", {}, r.rows.map(function (row) {
      return el("li", {}, [row.name + ": ",
        row.fee !== null ? link(row.source, C.fmtEur(row.fee) + " (" + row.pro + ", " + row.year + ")") : (row.fee_status === "no_public_price" ? "no public price" : "not checked yet"),
        row.threshold ? " · " + row.threshold : null]);
    })));
  }

  function renderPicker() {
    var p = document.getElementById("picker");
    countries.forEach(function (c) {
      p.appendChild(el("label", {}, [el("input", { type: "checkbox", value: c.country }), " " + c.name,
        c.fee_status === "official" ? " ●" : null]));
    });
    p.addEventListener("change", renderResult);
    document.getElementById("kg").addEventListener("input", renderResult);
    document.getElementById("all-official").addEventListener("click", function () {
      p.querySelectorAll("input").forEach(function (i) {
        var c = countries.filter(function (x) { return x.country === i.value; })[0];
        i.checked = c.fee_status === "official";
      });
      renderResult();
    });
    document.getElementById("clear").addEventListener("click", function () {
      p.querySelectorAll("input").forEach(function (i) { i.checked = false; });
      renderResult();
    });
  }

  fetch("site.json").then(function (r) { return r.json(); }).then(function (d) {
    countries = d.countries.slice().sort(function (a, b) { return a.name.localeCompare(b.name); });
    document.getElementById("meta").textContent = d.counts.total + " countries · " + d.counts.official_fee +
      " with an official minimum fee · " + d.counts.skeleton + " skeletons · data built " + d.generated + " · ● = official fee";
    renderPicker();
    renderTable();
    renderDetails();
    renderResult();
    document.getElementById("filter").addEventListener("change", renderTable);
    document.getElementById("q").addEventListener("input", renderTable);
  });
})();
