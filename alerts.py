"""GitHub Actions notifications for filing transitions and run failures."""


def snapshot(db):
    return {(ticker, accession): status for ticker, accession, status in
            db.execute("SELECT ticker,accession,status FROM filings")}


def changes(before, after):
    items = []
    for key, status in sorted(after.items()):
        ticker, accession = key
        previous = before.get(key)
        if previous == status:
            continue
        change = f"{previous} → {status}" if previous else f"discovered ({status})"
        items.append(f"{ticker} {accession} {change}")
    return items


def annotations(audit):
    for field, level in (("changes", "notice"), ("errors", "error")):
        for message in audit[field]:
            clean = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            yield f"::{level} title=SEC review::{clean}"
