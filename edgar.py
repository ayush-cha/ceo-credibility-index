"""Discover recent earnings 8-Ks. Only registered CIKs and SEC links are used."""
from datetime import date
import json
import os
import re
import time
from urllib.request import Request, urlopen

from storage import COMPANIES


def get(url):
    agent = os.environ.get("SEC_USER_AGENT", "").strip()
    if not agent:
        raise ValueError("Set SEC_USER_AGENT to your organisation and contact email")
    if not re.fullmatch(r"https://(?:data|www)\.sec\.gov/[a-zA-Z0-9._/-]+", url):
        raise ValueError("Expected SEC URL")
    time.sleep(0.55)
    with urlopen(Request(url, headers={"User-Agent": agent}), timeout=30) as response:
        payload = response.read(12_000_001)
    if len(payload) > 12_000_000:
        raise ValueError("Oversized response")
    return payload


def filings(ticker, payload, since):
    cik = COMPANIES[ticker]["cik"]
    if str(payload["cik"]).zfill(10) != cik:
        raise ValueError("Unexpected issuer")
    recent = payload["filings"]["recent"]
    fields = ("form", "items", "filingDate", "accessionNumber", "primaryDocument")
    for form, items, filed, acc, document in zip(*(recent[k] for k in fields), strict=True):
        if form not in ("8-K", "8-K/A") or "2.02" not in re.split(r"[,;\s]+", items or ""):
            continue
        if date.fromisoformat(filed) < since:
            continue
        if not re.fullmatch(r"\d{10}-\d{2}-\d{6}", acc):
            raise ValueError("Bad accession")
        if not re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*\.html?", document, re.I):
            raise ValueError("Bad primary document")
        base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/"
        yield ticker, acc, filed, form, base + document


def discover(db, ticker, since, fetch=get):
    cik = COMPANIES[ticker]["cik"]
    payload = json.loads(fetch(f"https://data.sec.gov/submissions/CIK{cik}.json"))
    rows = list(filings(ticker, payload, since))
    with db:
        return db.executemany(
            "INSERT INTO filings(ticker,accession,filed,form,url) VALUES(?,?,?,?,?) "
            "ON CONFLICT(ticker,accession) DO NOTHING", rows).rowcount
