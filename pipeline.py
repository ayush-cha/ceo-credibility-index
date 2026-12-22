"""On-demand discovery and review queue. Never edits the published ledger."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import sqlite3

from edgar import discover, get
from extract import exhibit_url, ADAPTERS
from storage import COMPANIES, connect, revalidate, assessment


def process(db, ticker, fetch=get):
    with db:
        revalidate(db, ticker)
    queue = db.execute("SELECT accession,filed,form,url FROM filings WHERE ticker=? "
                       "AND status IN ('new','retry') ORDER BY filed,accession", (ticker,)).fetchall()
    for acc, filed, form, url in queue:
        link = digest = None
        try:
            if form != "8-K" or COMPANIES[ticker]["adapter"] not in ADAPTERS:
                raise ValueError("Amendment or issuer without a reviewed parser")
            link = exhibit_url(url, fetch(url))
            body = fetch(link)
            digest = hashlib.sha256(body).hexdigest()
            rows = ADAPTERS[COMPANIES[ticker]["adapter"]](body)
            status, note = assessment(db, ticker, acc, filed, rows)
            with db:
                db.executemany("INSERT INTO candidates VALUES (?,?,?,?,?,?,?,?,?,?)",
                               [(ticker, acc, *r) for r in rows])
                db.execute("UPDATE filings SET status=?,note=?,exhibit=?,digest=? "
                           "WHERE ticker=? AND accession=?", (status, note, link, digest, ticker, acc))
        except (OSError, ValueError, ArithmeticError, sqlite3.IntegrityError) as exc:
            status = "retry" if isinstance(exc, OSError) else "review"
            note = type(exc).__name__ if status == "retry" else str(exc)
            with db:
                db.execute("UPDATE filings SET status=?,note=?,exhibit=?,digest=? "
                           "WHERE ticker=? AND accession=?",
                           (status, note, link, digest, ticker, acc))
            if status == "retry":
                break  # Do not keep requesting after an SEC refusal.


def report(db, ticker):
    db.row_factory = sqlite3.Row
    result = []
    for row in db.execute("SELECT * FROM filings WHERE ticker=? ORDER BY filed DESC", (ticker,)):
        details = db.execute("SELECT * FROM candidates WHERE ticker=? AND accession=? "
                             "ORDER BY quarter,metric", (ticker, row["accession"]))
        result.append(dict(row, rows=[dict(x) for x in details]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticker", choices=COMPANIES)
    parser.add_argument("--since", type=date.fromisoformat, required=True)
    parser.add_argument("--discover-only", action="store_true")
    args = parser.parse_args()
    folder = Path(".local")
    folder.mkdir(exist_ok=True)
    db = connect(folder / "study.sqlite")
    try:
        count = discover(db, args.ticker, args.since)
        if not args.discover_only:
            process(db, args.ticker)
        records = report(db, args.ticker)
        dest = folder / f"{args.ticker}.json"
        dest.write_text(json.dumps(records, indent=2), encoding="utf8")
        print(count, "new filings.", len(records), "total.", dest)
        for f in records:
            print(f["filed"], f["accession"], f["status"], f["note"] or "")
        if any(f["status"] in ("review", "retry") for f in records):
            raise SystemExit(2)
    finally:
        db.close()


if __name__ == "__main__":
    main()
