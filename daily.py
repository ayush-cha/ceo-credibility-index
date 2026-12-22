"""One daily SEC pass. Only the local review workspace is writable."""
from collections import Counter
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
import json
import os
import re
import sqlite3

from alerts import annotations, changes, snapshot
from edgar import discover, get
from pipeline import process, report
from storage import COMPANIES, connect

START = date(2025, 11, 1)


def save(folder, filename, data):
    temporary = folder / (filename + ".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    temporary.replace(folder / filename)


def run(folder, fetch=get):
    folder.mkdir(parents=True, exist_ok=True)
    audit = dict(started=datetime.now(timezone.utc).isoformat(), issuers={}, errors=[], changes=[])
    try:
        path = folder / "study.sqlite"
        before = {}
        if path.exists():
            with closing(sqlite3.connect(path)) as previous:
                if previous.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='filings'").fetchone():
                    before = snapshot(previous)
        with closing(connect(path)) as db:
            for ticker, company in COMPANIES.items():
                mode = "extract" if company["adapter"] else "detect"
                result = dict(mode=mode, added=0, checked=False)
                audit["issuers"][ticker] = result
                network_failure = False
                try:
                    result["added"] = discover(db, ticker, START, fetch)
                    result["checked"] = True
                    if mode == "extract":
                        process(db, ticker, fetch)
                except (ValueError, KeyError, TypeError, OSError) as exc:
                    network_failure = isinstance(exc, OSError)
                    # Avoid recording request headers or raw response bodies.
                    audit["errors"].append(f"{ticker} discovery failed ({type(exc).__name__})")
                records = report(db, ticker)
                save(folder, ticker + ".json", records)
                result["counts"] = dict(Counter(f["status"] for f in records))
                result["latest"] = records[0]["filed"] if records else None
                for f in records:
                    if f["status"] in ("review", "retry") and mode == "extract":
                        audit["errors"].append(f"{ticker} {f['accession']} {f['status']} ({f['note']})")
                if network_failure or (mode == "extract" and result["counts"].get("retry")):
                    audit["errors"].append("Network failure. Remaining requests deferred.")
                    break
            audit["changes"] = changes(before, snapshot(db))
    except (sqlite3.Error, OSError, ValueError, KeyError) as exc:
        audit["errors"].append(f"Workspace failure ({type(exc).__name__})")
    audit["finished"] = datetime.now(timezone.utc).isoformat()
    save(folder, "daily.json", audit)
    return audit


def main():
    agent = os.environ.get("SEC_USER_AGENT", "").strip()
    if not agent.isascii() or not agent.isprintable() or not re.search(r"\S+@\S+\.\S+", agent):
        raise SystemExit("Configure SEC_USER_AGENT with an identifying contact email.")
    audit = run(Path(".local"))
    lines = ["## Daily SEC review", ""]
    for ticker, r in audit["issuers"].items():
        status = "checked" if r["checked"] else "check failed"
        counts = ", ".join(f"{n} {s}" for s, n in r["counts"].items()) or "no filings"
        lines.append(f"- {ticker} ({r['mode']}, {status}) — {r['added']} added, "
                     f"{counts}. Latest filing {r['latest'] or 'unavailable'}.")
    if audit["changes"]:
        lines.extend(["", "### Filing changes", ""])
        lines.extend("- " + message for message in audit["changes"])
    if audit["errors"]:
        lines.extend(["", "### Needs attention", ""])
    if os.getenv("GITHUB_ACTIONS") == "true":
        for command in annotations(audit):
            print(command)
    lines.extend("- " + error for error in audit["errors"])
    print("\n".join(lines))
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as f:
            print("\n".join(lines), file=f)
    return 2 if audit["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
