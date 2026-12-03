import copy
import csv
import json

import pytest

from epr.data import cheapest_official_fee, export, load_all, validate

BASE = {
    "country": "AT",
    "name": "Austria",
    "updated": "2026-12-03",
    "register": {"name": "x", "url": "https://a.at", "source": {"url": "https://a.at", "type": "official", "checked": "2026-12-03"}},
    "authorised_rep": {"required": "unknown", "status": "unknown", "source": None},
    "small_threshold": {"note": "none"},
    "pros": [],
}


def doc(**changes):
    d = copy.deepcopy(BASE)
    d.update(changes)
    return d


def test_repo_data_is_valid():
    docs = load_all()
    assert {d["country"] for d in docs} >= {"DE", "FR", "IT", "ES", "NL", "AT", "PL", "BE"}


def test_base_is_valid():
    assert validate(doc(), "at.yaml") == []


def test_filename_must_match():
    assert any("file name" in e for e in validate(doc(), "de.yaml"))


def test_not_eu_country():
    assert validate(doc(country="UK"), "uk.yaml")


def test_fee_from_consultancy_is_rejected():
    pros = [{"name": "X", "year": 2026, "min_fee_eur": 99,
             "source": {"url": "https://c.com", "type": "consultancy", "checked": "2026-12-03"}}]
    errs = validate(doc(pros=pros), "at.yaml")
    assert any("official source" in e for e in errs)


def test_fee_needs_year():
    pros = [{"name": "X", "min_fee_eur": 99,
             "source": {"url": "https://o.at", "type": "official", "checked": "2026-12-03"}}]
    assert any("tariff year" in e for e in validate(doc(pros=pros), "at.yaml"))


def test_negative_fee_rejected():
    pros = [{"name": "X", "year": 2026, "min_fee_eur": -1,
             "source": {"url": "https://o.at", "type": "official", "checked": "2026-12-03"}}]
    assert validate(doc(pros=pros), "at.yaml")


def test_pro_without_fee_may_lack_source():
    pros = [{"name": "X", "min_fee_eur": None, "source": None}]
    assert validate(doc(pros=pros), "at.yaml") == []


def test_threshold_number_needs_official_source():
    th = {"note": "x", "kg_per_year": 1500}
    assert any("small_threshold" in e for e in validate(doc(small_threshold=th), "at.yaml"))


def test_rep_in_force_needs_official_source():
    rep = {"required": "yes", "status": "in_force",
           "source": {"url": "https://c.com", "type": "consultancy", "checked": "2026-12-03"}}
    assert any("authorised_rep" in e for e in validate(doc(authorised_rep=rep), "at.yaml"))


def test_rep_proposed_may_cite_consultancy():
    rep = {"required": "unknown", "status": "proposed",
           "source": {"url": "https://c.com", "type": "consultancy", "checked": "2026-12-03"}}
    assert validate(doc(authorised_rep=rep), "at.yaml") == []


def test_http_source_rejected():
    reg = {"name": "x", "source": {"url": "http://a.at", "type": "official", "checked": "2026-12-03"}}
    assert any("https" in e for e in validate(doc(register=reg), "at.yaml"))


def test_unconfirmed_needs_claim_and_source():
    errs = validate(doc(unconfirmed=[{"claim": "", "source": None}]), "at.yaml")
    assert len(errs) == 2


def test_cheapest_official_fee_ignores_unknown():
    d = doc(pros=[
        {"name": "A", "min_fee_eur": None, "source": None},
        {"name": "B", "year": 2026, "min_fee_eur": 90, "source": {"type": "official"}},
        {"name": "C", "year": 2026, "min_fee_eur": 39, "source": {"type": "official"}},
    ])
    assert cheapest_official_fee(d) == 39
    assert cheapest_official_fee(doc()) is None


def test_known_figures():
    by = {d["country"]: d for d in load_all()}
    assert cheapest_official_fee(by["AT"]) == 90
    assert cheapest_official_fee(by["FR"]) == 110
    assert cheapest_official_fee(by["DE"]) == 39
    assert cheapest_official_fee(by["NL"]) == 0
    assert cheapest_official_fee(by["IT"]) is None


def test_export(tmp_path):
    docs = load_all()
    export(docs, tmp_path)
    data = json.loads((tmp_path / "countries.json").read_text())
    assert len(data) == len(docs)
    rows = list(csv.DictReader(open(tmp_path / "countries.csv")))
    assert {r["country"] for r in rows} == {d["country"] for d in docs}
    assert next(r for r in rows if r["country"] == "AT")["cheapest_official_min_fee_eur"] == "90"


SKEL = {"register": {"name": None, "url": None, "source": None}}


def test_skeleton_may_lack_register():
    assert validate(doc(coverage="skeleton", **SKEL), "at.yaml") == []


def test_non_skeleton_needs_register_source():
    assert any("register" in e for e in validate(doc(**SKEL), "at.yaml"))


def test_skeleton_with_register_url_needs_source():
    reg = {"name": "x", "url": "https://r.at", "source": None}
    assert validate(doc(coverage="skeleton", register=reg), "at.yaml")


def test_bad_coverage_rejected():
    assert any("coverage" in e for e in validate(doc(coverage="done"), "at.yaml"))


def test_see_also_checked():
    rep = {"required": "unknown", "status": "unknown", "source": None, "see_also": {"url": "http://x", "type": "official", "checked": "2026-12-03"}}
    assert any("see_also" in e for e in validate(doc(authorised_rep=rep), "at.yaml"))


def test_all_eu27_present():
    from epr.data import EU27
    assert {d["country"] for d in load_all()} == EU27


def test_france_has_two_official_flat_fees():
    fr = next(d for d in load_all() if d["country"] == "FR")
    names = {p["name"] for p in fr["pros"] if p.get("flat_fee_eur") == 110}
    assert names == {"Citeo", "Adelphe"}
