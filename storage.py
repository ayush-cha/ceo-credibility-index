"""Issuer registry, validated historical ledgers and local SQLite workspace."""
import csv
from datetime import date
import json
from pathlib import Path
import re
import sqlite3

ROOT = Path(__file__).resolve().parent
COMPANIES = json.loads((ROOT / "data/companies.json").read_text(encoding="utf8"))


def quarter_id(label):
    if not re.fullmatch(r"\d{4}Q[1-4]", label):
        raise ValueError(f"Invalid period {label}")
    return int(label[:4]) * 4 + int(label[-1]) - 1


def period(i):
    return f"{i // 4}Q{i % 4 + 1}"


def ledger(ticker):
    company = COMPANIES[ticker]
    if not company["ledger"]:
        return []
    with (ROOT / "data" / company["ledger"]).open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    expected = {(period(i), metric)
                for i in range(quarter_id(company["first"]), quarter_id(company["last"]) + 1)
                for metric in company["metrics"]}
    for row in rows:
        key = row["quarter"], row["metric"]
        if key not in expected:
            raise ValueError(f"Duplicate or unexpected entry {key}")
        expected.remove(key)
        if date.fromisoformat(row["issued"]) >= date.fromisoformat(row["reported"]):
            raise ValueError("Forecast must precede release")
        for field in ("guidance_url", "results_url"):
            host = re.escape(company["ir_host"])
            sec = rf"https://www.sec.gov/Archives/edgar/data/{int(company['cik'])}/[0-9]{{18}}/[a-zA-Z0-9._-]+[.]htm"
            ir = rf"https://{host}/[a-zA-Z0-9._/-]+"
            if re.fullmatch(sec, row[field]):
                continue
            if company["ir_host"] == "www.sec.gov" or not re.fullmatch(ir, row[field]):
                raise ValueError("Invalid source URL")
    if expected:
        raise ValueError(f"Missing observations {expected}")
    return rows


def validate(db, ticker, accession, filed, rows):
    matched = 0
    for quarter, metric, kind, low, high, actual, basis, _ in rows:
        key = ticker, quarter, metric
        duplicate = db.execute(
            "SELECT accession FROM candidates WHERE ticker=? AND quarter=? "
            "AND metric=? AND kind=? AND accession<>?", (*key, kind, accession)).fetchone()
        if duplicate:
            raise ValueError(f"Overlapping source {duplicate[0]} for {quarter} {metric}")
        ref = db.execute("SELECT low,high,actual,guidance_basis,issued,reported "
                         "FROM observations WHERE ticker=? AND quarter=? AND metric=?", key).fetchone()
        if ref:
            if kind == "guidance":
                same = (low, high, basis, filed) == (ref[0], ref[1], ref[3], ref[4])
            else:
                same = (actual, filed) == (ref[2], ref[5])
            if not same:
                raise ValueError(f"Ledger mismatch for {quarter} {metric} {kind}")
            matched += 1
        else:
            d = date.fromisoformat(filed)
            end_month = COMPANIES[ticker].get("fiscal_year_end_month", 12)
            fiscal_period = d.year * 4 + (d.month - 1 + 12 - end_month) // 3
            offset = quarter_id(quarter) - fiscal_period
            if offset != (0 if kind == "guidance" else -1):
                raise ValueError("Check release date against quarter")
    return matched


def assessment(db, ticker, accession, filed, rows):
    expected = {(metric, kind) for metric in COMPANIES[ticker].get("metrics", [])
                for kind in ("guidance", "actual")}
    if not rows or len(rows) != len(expected) or {(r[1], r[2]) for r in rows} != expected:
        raise ValueError("Incomplete filing evidence")
    matches = validate(db, ticker, accession, filed, rows)
    return ("matched" if matches == len(rows) else "pending",
            f"{matches}/{len(rows)} source rows matched")


def revalidate(db, ticker):
    """Reconcile saved evidence inside the caller's transaction without SEC requests."""
    saved = db.execute("SELECT accession,filed,status,note FROM filings WHERE ticker=? "
                       "AND status IN ('matched','pending','review')", (ticker,)).fetchall()
    for acc, filed, previous, old_note in saved:
        rows = db.execute("SELECT quarter,metric,kind,low,high,actual,basis,evidence "
                          "FROM candidates WHERE ticker=? AND accession=? ORDER BY quarter,metric",
                          (ticker, acc)).fetchall()
        if not rows and previous == "review":
            continue  # Preserve manual review reasons for filings that failed extraction.
        try:
            status, note = assessment(db, ticker, acc, filed, rows)
        except ValueError as exc:
            status, note = "review", str(exc)
        if (status, note) != (previous, old_note):
            db.execute("UPDATE filings SET status=?,note=? WHERE ticker=? AND accession=?",
                       (status, note, ticker, acc))


def connect(path):
    from build import load
    db = sqlite3.connect(path)
    db.executescript("""
    PRAGMA foreign_keys = ON;
    CREATE TABLE IF NOT EXISTS issuers(
        ticker TEXT PRIMARY KEY, cik TEXT NOT NULL UNIQUE, name TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS observations(
        ticker TEXT REFERENCES issuers, quarter TEXT, metric TEXT, unit TEXT,
        low INTEGER, high INTEGER, actual INTEGER, issued TEXT, reported TEXT,
        guidance_url TEXT, results_url TEXT, guidance_basis TEXT,
        PRIMARY KEY(ticker, quarter, metric),
        CHECK(high>low AND low>0 AND actual>=0 AND issued<reported));
    CREATE TABLE IF NOT EXISTS filings(
        ticker TEXT REFERENCES issuers, accession TEXT, filed TEXT, form TEXT,
        url TEXT, status TEXT DEFAULT 'new', note TEXT, exhibit TEXT, digest TEXT,
        PRIMARY KEY(ticker, accession));
    CREATE TABLE IF NOT EXISTS candidates(
        ticker TEXT, accession TEXT, quarter TEXT, metric TEXT, kind TEXT,
        low INTEGER, high INTEGER, actual INTEGER, basis TEXT, evidence TEXT,
        PRIMARY KEY(ticker, accession, quarter, metric, kind),
        FOREIGN KEY(ticker, accession) REFERENCES filings);
    """)
    with db:
        for ticker, cfg in COMPANIES.items():
            db.execute("INSERT INTO issuers VALUES (?,?,?) ON CONFLICT(ticker) "
                       "DO UPDATE SET name=excluded.name", (ticker, cfg["cik"], cfg["name"]))
            if db.execute("SELECT cik FROM issuers WHERE ticker=?", (ticker,)).fetchone()[0] != cfg["cik"]:
                raise ValueError("CIK changed. Review before rebuilding the database.")
            db.execute("DELETE FROM observations WHERE ticker=?", (ticker,))
            db.executemany("""INSERT INTO observations VALUES (
                :ticker,:quarter,:metric,'USD millions',:low,:high,:actual,:issued,
                :reported,:guidance_url,:results_url,:guidance_basis)""",
                [dict(r, ticker=ticker) for r in load(ticker)])
            revalidate(db, ticker)
    return db
