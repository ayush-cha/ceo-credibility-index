"""Strict adapters for quarterly earnings Exhibit 99.1."""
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


def extract_lyft(body):
    doc = Exhibit()
    doc.feed(body.decode("utf8"))
    text = " ".join(" ".join(doc.parts).split())
    if not re.search(r"\bLyft,? Inc\b", text, re.I):
        raise ValueError("Wrong release identity")
    guide = one(r"\b(?:(First|Second|Third|Fourth) Quarter (20\d\d)|Q([1-4])['’](\d\d)) Outlook\b",
                text, "Lyft outlook")
    if guide[1]:
        q = "first second third fourth".split().index(guide[1].lower()) + 1
        year = int(guide[2])
    else:
        q, year = int(guide[3]), 2000 + int(guide[4])
    prev = q-1 or 4
    y = year - int(q == 1)
    dates = ("March 31", "June 30", "September 30", r"Dec(?:ember|\.) 31")
    header = one(r"Financial and Operational Results (?:through the Fourth Quarter of \d{4} )?"
                 r"Three Months Ended (?:Year Ended December 31, )?"
                 + dates[prev-1] + rf", {y} [^()]+ \(in millions, except for percentages\)",
                 text, "Lyft current quarter first")
    outlook = text[guide.end():header.start()]
    m = one(r"Gross Bookings of (?:approximately )?\$ *(\d+(?:\.\d+)?) billion "
            r"to \$ *(\d+(?:\.\d+)?) billion\b", outlook, "Lyft bookings outlook")
    lo, hi = [Decimal(v)*1000 for v in m.groups()]
    if not 0 < lo < hi < 10**12 or any(v != int(v) for v in (lo, hi)):
        raise ValueError("Invalid USD million range")
    table = text[header.end():header.end()+700]
    actual = one(r"Gross Bookings \$ *([1-9]\d{0,2}(?:,\d{3})+\.\d) \$", table, "Lyft bookings")
    return [(f"{year}Q{q}", "Gross Bookings", "guidance", int(lo), int(hi), None, "direct range", m[0]),
            (f"{y}Q{prev}", "Gross Bookings", "actual", None, None,
             float(actual[1].replace(",", "")), "reported", actual[0])]


ORDINALS = ("first", "second", "third", "fourth")
QUARTER = r"(first|second|third|fourth) quarter"


def january_revenue(body, ticker):
    """Match fiscal outlook to the first GAAP quarterly column for January year ends."""
    doc = Exhibit()
    doc.feed(body.decode("utf8"))
    text = " ".join(" ".join(doc.parts).split())
    if ticker == "ZM":
        title = r"Zoom Communications Reports (?:Financial Results for the )?"
        outlook = (QUARTER + r" Fiscal Year (20\d\d): Total revenue is expected to be between "
                   r"\$(\d+\.\d{3}) billion and \$(\d+\.\d{3}) billion")
        units = r"\(Unaudited, in thousands, except share and per share amounts\)"
        revenue = r"Revenue \$ (\d{1,3}(?:,\d{3})+) \$"
        scale = 1000
    elif ticker == "OKTA":
        title = r"Okta Announces "
        outlook = (r"For the " + QUARTER + r" of fiscal (20\d\d), the Company expects: "
                   r"(?:• )?Total revenue of \$([0-9]\d{0,2}(?:,\d{3})*) million to \$([0-9]\d{0,2}(?:,\d{3})*) million")
        units = r"\(dollars in millions, shares in thousands, except per share data\) \(unaudited\)"
        revenue = r"Revenue: Subscription .{1,150}?Professional services and other [\d, ]+Total revenue ([0-9]\d{0,2}(?:,\d{3})*) "
        scale = 1
    else:
        raise ValueError("Unsupported issuer")
    headline = one(title + QUARTER + r" (?:of |and )?Fiscal Year (20\d\d)", text, "Fiscal results")
    q = ORDINALS.index(headline[1].lower()) + 1
    year = int(headline[2])
    guide = one(outlook, text, "Revenue guidance")
    if (guide[1].lower(), int(guide[2])) != (ORDINALS[q % 4], year + (q == 4)):
        raise ValueError("Outlook is not for the following fiscal quarter")
    end = ("April 30", "July 31", "October 31", "January 31")[q-1]
    calendar = year - (q != 4)
    columns = f"{calendar} {calendar-1}"
    extra = ("", "Six Months", "Nine Months", "(?:Year|Twelve Months)")[q-1]
    dates = f"{end}, {extra} Ended {end}, {columns} {columns}" if extra else f"{end}, {columns}"
    result = one(r"Statements of Operations " + units + " Three Months Ended " +
                 dates + " " + revenue, text, "Quarterly revenue")
    low, high = (int(Decimal(v.replace(",", "")) * scale) for v in guide.groups()[2:])
    actual = int(result[1].replace(",", "")) / scale
    if not 0 < low < high or actual <= 0:
        raise ValueError("Invalid revenue values")
    return [(f"{guide[2]}Q{q%4+1}", "Revenue", "guidance", low, high, None, "direct range", guide[0]),
            (f"{year}Q{q}", "Revenue", "actual", None, None, actual, "reported", result[0])]


ADAPTERS = {"uber": extract, "lyft": extract_lyft,
            "zoom": lambda body: january_revenue(body, "ZM"),
            "okta": lambda body: january_revenue(body, "OKTA")}
