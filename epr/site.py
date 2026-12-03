"""Build the static site: summary JSON for the browser, change feed, assets.

`python -m epr.site [out_dir]` validates the data, writes the JSON/CSV
exports, a flat `site.json` that the page renders, appends changes of the
key fields to `data/events.json` (compared with `data/snapshot.json`) and
writes `feed.xml`.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path
from xml.sax.saxutils import escape

from . import data

ROOT = data.ROOT
SITE_SRC = ROOT / "site"
EVENTS = ROOT / "data" / "events.json"
SNAPSHOT = ROOT / "data" / "snapshot.json"
SITE_URL = "https://jesusborobia3.github.io/packaging-epr-table/"

REP_LABEL = {
    "yes": "Yes",
    "no": "No",
    "unknown": "Not confirmed",
    "from 2026-08-12": "From 12 Aug 2026 (PPWR art. 45)",
}


def _cheapest_pro(doc: dict) -> dict | None:
    pros = [
        p for p in doc.get("pros") or []
        if p.get("min_fee_eur") is not None and (p.get("source") or {}).get("type") == "official"
    ]
    return min(pros, key=lambda p: p["min_fee_eur"]) if pros else None


def fee_status(doc: dict) -> str:
    """official | no_public_price | not_checked"""
    if _cheapest_pro(doc):
        return "official"
    if doc.get("pros"):
        return "no_public_price"
    return "not_checked"


def summarize(doc: dict) -> dict:
    pro = _cheapest_pro(doc)
    reg = doc.get("register") or {}
    rep = doc["authorised_rep"]
    th = doc["small_threshold"]
    return {
        "country": doc["country"],
        "name": doc["name"],
        "coverage": doc.get("coverage", "partial"),
        "updated": data._as_date(doc["updated"]).isoformat(),
        "fee_status": fee_status(doc),
        "min_fee_eur": pro["min_fee_eur"] if pro else None,
        "fee_pro": pro["name"] if pro else None,
        "fee_year": pro.get("year") if pro else None,
        "fee_vat": pro.get("vat") if pro else None,
        "fee_source": (pro.get("source") or {}).get("url") if pro else None,
        "flat_fee_eur": pro.get("flat_fee_eur") if pro else None,
        "flat_fee_condition": pro.get("flat_fee_condition") if pro else None,
        "pros": [
            {"name": p["name"], "url": p.get("url"), "min_fee_eur": p.get("min_fee_eur"),
             "year": p.get("year"), "note": p.get("note")}
            for p in doc.get("pros") or []
        ],
        "register_name": reg.get("name"),
        "register_url": reg.get("url"),
        "register_fee_eur": reg.get("fee_eur"),
        "rep_required": str(rep.get("required")),
        "rep_label": REP_LABEL.get(str(rep.get("required")), str(rep.get("required"))),
        "rep_status": rep.get("status"),
        "rep_note": rep.get("note"),
        "rep_source": (rep.get("source") or {}).get("url"),
        "threshold_note": th.get("note"),
        "threshold_kg": th.get("kg_per_year"),
        "threshold_units": th.get("units_per_year"),
        "threshold_until": th.get("until"),
        "unconfirmed": [
            {"claim": u["claim"], "source": u["source"]["url"]} for u in doc.get("unconfirmed") or []
        ],
        "gaps": list(doc.get("gaps") or []),
    }


def snapshot(summaries: list[dict]) -> dict:
    keys = ("coverage", "fee_status", "min_fee_eur", "fee_pro", "fee_year", "rep_required", "rep_status",
            "threshold_kg", "threshold_units")
    return {s["country"]: {k: s[k] for k in keys} for s in summaries}


def diff(old: dict, new: dict, when: str) -> list[dict]:
    events = []
    for code in sorted(new):
        if code not in old:
            events.append({"date": when, "country": code, "field": "country", "old": None,
                           "new": "added"})
            continue
        for k, v in new[code].items():
            if old[code].get(k) != v:
                events.append({"date": when, "country": code, "field": k, "old": old[code].get(k),
                               "new": v})
    return events


FIELD_LABEL = {
    "coverage": "coverage",
    "fee_status": "fee status",
    "min_fee_eur": "cheapest official minimum fee (€)",
    "fee_pro": "cheapest scheme",
    "fee_year": "tariff year",
    "rep_required": "authorised representative",
    "rep_status": "representative rule status",
    "threshold_kg": "small-producer threshold (kg/year)",
    "threshold_units": "small-producer threshold (units/year)",
    "country": "country",
}


def render_feed(events: list[dict], names: dict[str, str], limit: int = 100) -> str:
    items = []
    for i, e in enumerate(reversed(events[-limit:])):
        name = names.get(e["country"], e["country"])
        if e["field"] == "country":
            title = f"{name}: added to the table"
        else:
            title = f"{name}: {FIELD_LABEL.get(e['field'], e['field'])} {e['old']} → {e['new']}"
        pub = dt.datetime.fromisoformat(e["date"]).replace(tzinfo=dt.timezone.utc)
        guid = f"{e['date']}-{e['country']}-{e['field']}-{e['new']}"
        items.append(
            "<item>"
            f"<title>{escape(title)}</title>"
            f"<link>{SITE_URL}#{e['country'].lower()}</link>"
            f"<guid isPermaLink=\"false\">{escape(guid)}</guid>"
            f"<pubDate>{pub.strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate>"
            "</item>"
        )
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<rss version="2.0"><channel>'
        "<title>Packaging EPR table: changes</title>"
        f"<link>{SITE_URL}</link>"
        "<description>Changes to official minimum fees, thresholds and the authorised representative rule, per EU country.</description>"
        + "".join(items)
        + "</channel></rss>\n"
    )


def update_events(summaries: list[dict], today: str, events_path: Path | None = None,
                  snapshot_path: Path | None = None) -> list[dict]:
    events_path = events_path or EVENTS
    snapshot_path = snapshot_path or SNAPSHOT
    events = json.loads(events_path.read_text(encoding="utf-8")) if events_path.exists() else []
    new = snapshot(summaries)
    if snapshot_path.exists():
        old = json.loads(snapshot_path.read_text(encoding="utf-8"))
        events += diff(old, new, today)
    snapshot_path.write_text(json.dumps(new, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                             encoding="utf-8")
    events_path.write_text(json.dumps(events, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return events


def build(out: Path, today: str | None = None) -> list[dict]:
    today = today or dt.date.today().isoformat()
    docs = data.load_all()
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(SITE_SRC, out)
    data.export(docs, out)
    summaries = [summarize(d) for d in docs]
    meta = {
        "generated": today,
        "countries": summaries,
        "counts": {
            "total": len(summaries),
            "official_fee": sum(s["fee_status"] == "official" for s in summaries),
            "skeleton": sum(s["coverage"] == "skeleton" for s in summaries),
        },
    }
    (out / "site.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    events = update_events(summaries, today)
    (out / "feed.xml").write_text(render_feed(events, {s["country"]: s["name"] for s in summaries}),
                                  encoding="utf-8")
    return summaries


if __name__ == "__main__":
    import sys

    s = build(ROOT / (sys.argv[1] if len(sys.argv) > 1 else "_site"))
    print(f"site built: {len(s)} countries")
