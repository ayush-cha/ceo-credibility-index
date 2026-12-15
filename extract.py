"""Strict adapter for Uber's quarterly earnings Exhibit 99.1."""
from decimal import Decimal
from html.parser import HTMLParser
import re

from storage import quarter_id


class Exhibit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.links = [], []
        self.skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "ix:hidden"):
            self.skip = True
        if tag == "a":
            self.links.append((len(self.parts), dict(attrs).get("href", "")))

    def handle_endtag(self, tag):
        if tag in ("style", "script", "ix:hidden"):
            self.skip = False

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def exhibit_url(primary, body):
    doc = Exhibit()
    doc.feed(body.decode("utf8"))
    links = set()
    for pos, ref in doc.links:
        label = " ".join(doc.parts[max(0, pos-6):pos+1])
        if re.search(r"\b99\.0?1\b", label) and re.fullmatch(
                r"[\w-][\w.-]*\.html?", ref or "", re.I | re.ASCII):
            links.add(ref)
    if len(links) != 1:
        raise ValueError("Require one local 99.1 exhibit")
    return primary.rsplit("/", 1)[0] + "/" + links.pop()


def one(pattern, text, label):
    matches = list(re.finditer(pattern, text, re.I))
    if len(matches) != 1:
        raise ValueError(f"{label}: found {len(matches)} matches")
    return matches[0]


def extract(body):
    doc = Exhibit()
    doc.feed(body.decode("utf8"))
    text = " ".join(" ".join(doc.parts).split())
    if not re.search(r"Uber Technologies,? Inc", text, re.I):
        raise ValueError("Wrong release identity")
    guide = one(r"Outlook for Q([1-4]) (20\d\d)\b", text, "outlook")
    target = guide[2] + "Q" + guide[1]
    title = one(r"Financial and Operational Highlights for "
                r"(First|Second|Third|Fourth) Quarter (20\d\d) Three Months Ended",
                text, "quarterly table")
    q = "first second third fourth".split().index(title[1].lower()) + 1
    reported = f"{title[2]}Q{q}"
    if quarter_id(target) != quarter_id(reported) + 1 or title.start() < guide.end():
        raise ValueError("Inconsistent periods")
    outlook = text[guide.end():title.start()]
    table = text[title.end():title.end()+1400].split("Free cash flow")[0]
    year = int(title[2])
    if not re.search(rf"In millions[^)]*\) {year-1} {year} ", table, re.I):
        raise ValueError("Unrecognised units or column order")
    rows = []
    for metric in ("Gross Bookings", "Adjusted EBITDA"):
        m = one(r"(translates to (?:reported )?)?"+metric+
                r" of \$ *([\d.]+) billion to \$ *([\d.]+) billion\b", outlook, metric)
        lo, hi = [Decimal(x)*1000 for x in m.groups()[1:]]
        if not 0 < lo < hi or any(n != int(n) for n in (lo, hi)):
            raise ValueError("Invalid USD million range")
        basis = "outlook translation" if m[1] else "direct range"
        rows.append((target, metric, "guidance", int(lo), int(hi), None, basis, m[0]))
        amount = r"([1-9]\d{0,2}(?:,\d{3})+|[1-9]\d*)"
        a = one(metric+r"(?: *\(\d\))? \$ *"+amount+r" \$ *"+amount+r"(?= )",
                table, metric+" result")
        rows.append((reported, metric, "actual", None, None,
                     int(a[2].replace(",", "")), "reported", a[0]))
    return rows
