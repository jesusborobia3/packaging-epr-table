"""Load, validate and export the per-country packaging EPR data.

Rule: every fact shown as data must come from an official source
(ministry, register, approved PRO). Consultancy claims live only under
`unconfirmed` and are never used as numbers.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
COUNTRIES_DIR = ROOT / "data" / "countries"

SOURCE_TYPES = {"official", "consultancy"}
REP_REQUIRED = {"yes", "no", "unknown", "from 2026-08-12"}
REP_STATUS = {"in_force", "proposed", "unknown"}
COVERAGE = {"skeleton", "partial", "full"}
EU27 = set(
    "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()
)


class ValidationError(Exception):
    pass


def _as_date(v) -> dt.date:
    if isinstance(v, dt.date):
        return v
    return dt.date.fromisoformat(str(v))


def _check_source(src, where: str, need_official: bool) -> list[str]:
    errs = []
    if src is None:
        return [f"{where}: missing source"]
    if not isinstance(src, dict):
        return [f"{where}: source must be a mapping"]
    url = src.get("url", "")
    if not re.match(r"^https://", str(url)):
        errs.append(f"{where}: source url must be https")
    t = src.get("type")
    if t not in SOURCE_TYPES:
        errs.append(f"{where}: source type must be one of {sorted(SOURCE_TYPES)}")
    elif need_official and t != "official":
        errs.append(f"{where}: a number or rule shown as data needs an official source (got {t})")
    try:
        _as_date(src.get("checked"))
    except (TypeError, ValueError):
        errs.append(f"{where}: source.checked must be a date")
    return errs


def validate(doc: dict, filename: str = "?") -> list[str]:
    errs: list[str] = []
    code = doc.get("country")
    if code not in EU27:
        errs.append(f"{filename}: country must be an EU-27 ISO code")
    elif Path(filename).stem.upper() not in (code, "?"):
        errs.append(f"{filename}: file name must match country code {code}")
    for key in ("name", "updated", "register", "authorised_rep", "small_threshold", "pros"):
        if key not in doc:
            errs.append(f"{filename}: missing '{key}'")
    if errs:
        return errs

    coverage = doc.get("coverage", "partial")
    if coverage not in COVERAGE:
        errs.append(f"{filename}: coverage must be one of {sorted(COVERAGE)}")
    reg = doc["register"] or {}
    if coverage != "skeleton" or reg.get("url") or reg.get("source") is not None:
        errs += _check_source(reg.get("source"), f"{filename}: register", True)

    rep = doc["authorised_rep"]
    if str(rep.get("required")) not in REP_REQUIRED:
        errs.append(f"{filename}: authorised_rep.required must be one of {sorted(REP_REQUIRED)}")
    if rep.get("status") not in REP_STATUS:
        errs.append(f"{filename}: authorised_rep.status must be one of {sorted(REP_STATUS)}")
    if str(rep.get("required")) != "unknown" and rep.get("status") == "in_force":
        errs += _check_source(rep.get("source"), f"{filename}: authorised_rep", True)
    elif rep.get("source") is not None:
        errs += _check_source(rep.get("source"), f"{filename}: authorised_rep", False)

    if rep.get("see_also") is not None:
        errs += _check_source(rep["see_also"], f"{filename}: authorised_rep.see_also", False)

    th = doc["small_threshold"]
    has_number = any(k in th for k in ("kg_per_year", "units_per_year"))
    if has_number:
        errs += _check_source(th.get("source"), f"{filename}: small_threshold", True)

    for i, pro in enumerate(doc["pros"] or []):
        where = f"{filename}: pros[{i}] {pro.get('name', '?')}"
        if not pro.get("name"):
            errs.append(f"{where}: missing name")
        fee_keys = [k for k in ("min_fee_eur", "flat_fee_eur") if pro.get(k) is not None]
        for k in fee_keys:
            if not isinstance(pro[k], (int, float)) or pro[k] < 0:
                errs.append(f"{where}: {k} must be a non-negative number")
        if fee_keys:
            errs += _check_source(pro.get("source"), where, True)
            if not isinstance(pro.get("year"), int):
                errs.append(f"{where}: fees need the tariff year")
        elif pro.get("source") is not None:
            errs += _check_source(pro.get("source"), where, False)

    for i, u in enumerate(doc.get("unconfirmed") or []):
        if not u.get("claim"):
            errs.append(f"{filename}: unconfirmed[{i}] needs a claim")
        errs += _check_source(u.get("source"), f"{filename}: unconfirmed[{i}]", False)
    return errs


def load_all(directory: Path = COUNTRIES_DIR) -> list[dict]:
    docs, errs = [], []
    for path in sorted(directory.glob("*.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        errs += validate(doc, path.name)
        docs.append(doc)
    if errs:
        raise ValidationError("\n".join(errs))
    return docs


def cheapest_official_fee(doc: dict) -> float | None:
    fees = [
        p["min_fee_eur"]
        for p in doc.get("pros") or []
        if p.get("min_fee_eur") is not None
        and (p.get("source") or {}).get("type") == "official"
    ]
    return min(fees) if fees else None


def _json_default(o):
    if isinstance(o, (dt.date, dt.datetime)):
        return o.isoformat()
    raise TypeError(type(o))


def export(docs: list[dict], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "countries.json").write_text(
        json.dumps(docs, ensure_ascii=False, indent=1, default=_json_default) + "\n",
        encoding="utf-8",
    )
    with open(out_dir / "countries.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "country", "name", "coverage", "register_url", "authorised_rep_required", "authorised_rep_status",
            "small_threshold", "cheapest_official_min_fee_eur", "updated",
        ])
        for d in docs:
            w.writerow([
                d["country"], d["name"], d.get("coverage", "partial"), (d["register"] or {}).get("url") or "",
                d["authorised_rep"].get("required"), d["authorised_rep"].get("status"),
                d["small_threshold"].get("note", ""),
                "" if cheapest_official_fee(d) is None else cheapest_official_fee(d),
                _as_date(d["updated"]).isoformat(),
            ])


if __name__ == "__main__":
    import sys

    docs = load_all()
    export(docs, ROOT / (sys.argv[1] if len(sys.argv) > 1 else "dist"))
    print(f"{len(docs)} countries OK")
