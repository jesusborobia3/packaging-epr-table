import json
import xml.etree.ElementTree as ET

from epr import data, site


def _docs():
    return {d["country"]: d for d in data.load_all()}


def test_summary_picks_cheapest_official_fee():
    docs = _docs()
    at = site.summarize(docs["AT"])
    assert at["fee_status"] == "official"
    assert at["min_fee_eur"] == 90 and at["flat_fee_eur"] == 150
    assert at["fee_source"].startswith("https://")


def test_fee_status_for_unpriced_and_skeleton():
    docs = _docs()
    assert site.fee_status(docs["ES"]) == "no_public_price"
    assert site.fee_status(docs["BG"]) == "not_checked"
    assert site.summarize(docs["BG"])["coverage"] == "skeleton"


def test_consultancy_figures_never_become_fees():
    for d in _docs().values():
        s = site.summarize(d)
        if s["min_fee_eur"] is not None:
            pro = [p for p in d["pros"] if p["name"] == s["fee_pro"]][0]
            assert pro["source"]["type"] == "official"


def test_diff_reports_changes_and_new_countries():
    old = {"FR": {"min_fee_eur": 80, "fee_year": 2025}}
    new = {"FR": {"min_fee_eur": 110, "fee_year": 2026}, "BG": {"min_fee_eur": None}}
    ev = site.diff(old, new, "2026-12-03")
    fields = {(e["country"], e["field"]) for e in ev}
    assert fields == {("FR", "min_fee_eur"), ("FR", "fee_year"), ("BG", "country")}


def test_update_events_first_run_has_no_events(tmp_path):
    sums = [site.summarize(d) for d in data.load_all()]
    ev = site.update_events(sums, "2026-12-03", tmp_path / "e.json", tmp_path / "s.json")
    assert ev == []
    ev = site.update_events(sums, "2026-12-04", tmp_path / "e.json", tmp_path / "s.json")
    assert ev == []
    snap = json.loads((tmp_path / "s.json").read_text())
    snap["AT"]["min_fee_eur"] = 80
    (tmp_path / "s.json").write_text(json.dumps(snap))
    ev = site.update_events(sums, "2026-12-05", tmp_path / "e.json", tmp_path / "s.json")
    assert ev == [{"date": "2026-12-05", "country": "AT", "field": "min_fee_eur", "old": 80, "new": 90}]


def test_feed_is_valid_rss():
    ev = [{"date": "2026-12-05", "country": "AT", "field": "min_fee_eur", "old": 80, "new": 90}]
    xml = site.render_feed(ev, {"AT": "Austria"})
    root = ET.fromstring(xml)
    items = root.findall("./channel/item")
    assert len(items) == 1
    assert items[0].find("title").text == "Austria: cheapest official minimum fee (€) 80 → 90"


def test_build_writes_site(tmp_path, monkeypatch):
    monkeypatch.setattr(site, "EVENTS", tmp_path / "e.json")
    monkeypatch.setattr(site, "SNAPSHOT", tmp_path / "s.json")
    out = tmp_path / "_site"
    sums = site.build(out, "2026-12-03")
    assert len(sums) == 27
    for f in ("index.html", "app.js", "calc.js", "style.css", "countries.json", "countries.csv",
              "site.json", "feed.xml"):
        assert (out / f).exists(), f
    assert "Not legal advice" in (out / "index.html").read_text()
    meta = json.loads((out / "site.json").read_text())
    assert meta["counts"]["total"] == 27 and meta["counts"]["official_fee"] >= 5
    ET.fromstring((out / "feed.xml").read_text())
