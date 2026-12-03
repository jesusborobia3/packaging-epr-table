import json

from epr import data, links


def test_collect_finds_every_source_with_its_place():
    urls = links.collect(data.load_all())
    assert all(u.startswith("https://") for u in urls)
    ara = [u for u in urls if "ARA-tariff-rates-2026.pdf" in u]
    assert ara and "AT:pros[0].source" in urls[ara[0]]
    assert len(urls) > 20


def test_pdf_hash_change_is_reported():
    old = {"u": {"sha256": "a", "fails": 0}}
    st, ev = links.compare(old, "u", {"ok": True, "status": 200, "pdf": True, "sha256": "b"}, "2026-12-07")
    assert ev == "pdf_changed" and st["changed"] == "2026-12-07" and st["sha256"] == "b"


def test_first_seen_pdf_is_not_a_change():
    st, ev = links.compare({}, "u", {"ok": True, "status": 200, "pdf": True, "sha256": "b"}, "d")
    assert ev is None and st["sha256"] == "b"


def test_one_failure_is_flaky_two_is_down_then_recovered():
    st1, e1 = links.compare({}, "u", {"ok": False, "status": None, "error": "TimeoutError"}, "d1")
    assert e1 == "flaky" and st1["fails"] == 1
    st2, e2 = links.compare({"u": st1}, "u", {"ok": False, "status": 404, "error": "HTTP 404"}, "d2")
    assert e2 == "down" and st2["fails"] == 2
    st3, e3 = links.compare({"u": st2}, "u", {"ok": False, "status": 404, "error": "HTTP 404"}, "d3")
    assert e3 == "still_down"
    st4, e4 = links.compare({"u": st3}, "u", {"ok": True, "status": 200, "pdf": False}, "d4")
    assert e4 == "recovered" and st4["fails"] == 0


def test_failure_keeps_last_hash():
    st, _ = links.compare({"u": {"sha256": "a", "fails": 0}}, "u", {"ok": False, "error": "x"}, "d")
    assert st["sha256"] == "a"


def test_report_ignores_flaky_and_still_down():
    evs = [{"event": "flaky", "url": "a", "where": ["AT:x"]},
           {"event": "still_down", "url": "b", "where": ["BE:x"]}]
    assert links.report(evs, "d") == ""
    body = links.report(evs + [{"event": "pdf_changed", "url": "c", "where": ["FR:pros[0].source"]}], "d")
    assert "PDF changed" in body and "FR:pros[0].source" in body and "a:" not in body


def test_run_writes_state_with_fake_fetcher(tmp_path):
    p = tmp_path / "links.json"
    calls = []

    def fake(url):
        calls.append(url)
        return {"ok": True, "status": 200, "pdf": url.endswith(".pdf"), "sha256": "h" if url.endswith(".pdf") else None}

    state, events = links.run(fetcher=fake, state_path=p, today="2026-12-07", pause=0)
    assert events == [] and len(calls) == len(state)
    saved = json.loads(p.read_text())
    assert all(v["fails"] == 0 for v in saved.values())


def test_bot_wall_is_not_a_failure():
    prev = {"u": {"fails": 1, "sha256": "a"}}
    st, ev = links.compare(prev, "u", {"ok": False, "blocked": True, "status": 403, "error": "HTTP 403"}, "d")
    assert ev is None and st["fails"] == 1 and st["blocked"] and st["sha256"] == "a"
