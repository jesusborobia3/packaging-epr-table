"""Weekly source checker.

Collects every source URL in data/countries/*.yaml, fetches it and compares the
result with data/links.json from the previous run:

- a source that fails in two runs in a row is reported as ``down`` (one failure
  is only ``flaky``, so a slow server does not open an issue);
- a PDF whose SHA-256 changed is reported as ``pdf_changed``: the PRO probably
  published a new tariff and the figure must be checked again;
- a source that answers again after being down is reported as ``recovered``;
- 401/403/429 are bot walls, not dead links: stored as ``blocked``, never reported.

HTML pages are not hashed (they change every week for unrelated reasons).

Usage: python -m epr.links [--report report.md]
Exit code 0 always; the workflow reads the report.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from epr import data

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "links.json"
UA = "packaging-epr-table link checker (+https://github.com/jesusborobia3/packaging-epr-table)"
TIMEOUT = 30
PAUSE = 1.0
# Bot walls (Akamai, rate limits): the page is probably fine for a person.
# Not counted as failures; the last hash is kept.
BLOCKED = {401, 403, 429}


def collect(docs: list[dict]) -> dict[str, list[str]]:
    """Map each https URL to the places (country:path) that cite it."""
    found: dict[str, list[str]] = {}

    def walk(node, path: str, country: str):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "url" and isinstance(v, str) and v.startswith("https://"):
                    found.setdefault(v, [])
                    where = f"{country}:{path or 'root'}"
                    if where not in found[v]:
                        found[v].append(where)
                else:
                    walk(v, f"{path}.{k}" if path else k, country)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{path}[{i}]", country)

    for d in docs:
        walk(d, "", d.get("country", "?"))
    return dict(sorted(found.items()))


def fetch(url: str) -> dict:
    """GET the URL and return {ok, status, pdf, sha256?, error?}."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            body = r.read(30_000_000)
            ctype = (r.headers.get("Content-Type") or "").lower()
            pdf = "pdf" in ctype or body[:5] == b"%PDF-"
            out = {"ok": True, "status": r.status, "pdf": pdf}
            if pdf:
                out["sha256"] = hashlib.sha256(body).hexdigest()
            return out
    except urllib.error.HTTPError as e:
        if e.code in BLOCKED:
            return {"ok": False, "blocked": True, "status": e.code, "pdf": False, "error": f"HTTP {e.code}"}
        return {"ok": False, "status": e.code, "pdf": False, "error": f"HTTP {e.code}"}
    except Exception as e:  # timeouts, DNS, TLS
        return {"ok": False, "status": None, "pdf": False, "error": type(e).__name__}


def compare(old: dict, url: str, res: dict, today: str) -> tuple[dict, str | None]:
    """Merge one result into the stored state and return (new_state, event or None)."""
    prev = old.get(url, {})
    st = {"checked": today, "status": res.get("status"), "pdf": res.get("pdf", False)}
    if res["ok"]:
        st["fails"] = 0
        st["sha256"] = res.get("sha256") or prev.get("sha256")
        if res.get("pdf") and prev.get("sha256") and res.get("sha256") != prev.get("sha256"):
            st["changed"] = today
            return st, "pdf_changed"
        if prev.get("changed"):
            st["changed"] = prev["changed"]
        return st, ("recovered" if prev.get("fails", 0) >= 2 else None)
    if res.get("blocked"):
        st.update({k: prev[k] for k in ("fails", "sha256", "changed") if k in prev})
        st.setdefault("fails", 0)
        st["blocked"] = True
        return st, None
    st["fails"] = prev.get("fails", 0) + 1
    st["error"] = res.get("error")
    if prev.get("sha256"):
        st["sha256"] = prev["sha256"]
    return st, ("down" if st["fails"] == 2 else ("still_down" if st["fails"] > 2 else "flaky"))


def report(events: list[dict], today: str) -> str:
    """Markdown body for the issue. Empty string if there is nothing to act on."""
    act = [e for e in events if e["event"] in ("down", "pdf_changed", "recovered")]
    if not act:
        return ""
    titles = {"pdf_changed": "PDF changed (new tariff?)", "down": "Source down twice in a row",
              "recovered": "Source back online"}
    lines = [f"Weekly source check, {today}.", ""]
    for kind in ("pdf_changed", "down", "recovered"):
        rows = [e for e in act if e["event"] == kind]
        if not rows:
            continue
        lines += [f"### {titles[kind]}", ""]
        for e in rows:
            extra = f" ({e['error']})" if e.get("error") else ""
            lines.append(f"- {e['url']}{extra}: cited in {', '.join(e['where'])}")
        lines.append("")
    lines.append("Check the source, update the YAML (figure, `checked` date) and open a PR. "
                 "This is an automatic report; nobody is on call.")
    return "\n".join(lines) + "\n"


def run(fetcher=fetch, state_path: Path = STATE, today: str | None = None, pause: float = PAUSE):
    today = today or dt.date.today().isoformat()
    urls = collect(data.load_all())
    old = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    new, events = {}, []
    for i, (url, where) in enumerate(urls.items()):
        if i and pause:
            time.sleep(pause)
        res = fetcher(url)
        st, ev = compare(old, url, res, today)
        new[url] = st
        if ev:
            events.append({"event": ev, "url": url, "where": where, "error": res.get("error")})
    state_path.write_text(json.dumps(new, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                          encoding="utf-8")
    return new, events


if __name__ == "__main__":
    out = None
    if "--report" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--report") + 1])
    today = dt.date.today().isoformat()
    state, events = run(today=today)
    body = report(events, today)
    ok = sum(1 for s in state.values() if s.get("fails", 0) == 0)
    print(f"{ok}/{len(state)} sources answered; {len(events)} events")
    for e in events:
        level = "warning" if e["event"] in ("down", "pdf_changed", "still_down") else "notice"
        print(f"::{level}::{e['event']}: {e['url']} ({', '.join(e['where'])})")
    if out:
        out.write_text(body, encoding="utf-8")
