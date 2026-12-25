"""Conservative local fact extraction. Text is only data. No online model or I/O."""

import re
from datetime import date
from decimal import Decimal
from .intelligence import money
from .store import require


def facts(text):
    require(isinstance(text, str) and len(text) <= 32000, 422, "document_size")
    s = text
    out = {
        "amounts": [],
        "effective_at": None,
        "obligation": None,
        "scope": None,
        "exceptions": None,
        "rate": None,
        "review": [],
    }
    previous_end = 0
    for m in re.finditer(
        r"(?<!\w)(INR|₹|Rs\.?|USD|\$|€|EUR)\s*(\d+(?:,\d+)*(?:\.\d+)?)(?:\s*(crore|lakh|करोड़|लाख|million)(?!\w))?",
        s,
        re.I,
    ):
        require(len(out["amounts"]) < 64, 413, "amount_count")
        currency = m[1].upper()
        prefix = " ".join(
            s[max(m.start() - 80, previous_end) : m.start()].lower().split()
        )
        previous_end = m.end()
        bases = {
            k
            for k, p in [
                ("signed_award", "signed award"),
                ("approved_ceiling", "ceiling"),
                ("annual_budget", "annual budget"),
                ("tender_value", "tender value"),
                ("disbursement", "disbursed"),
                ("realized_revenue", "realized revenue"),
                ("estimated_capital_cost", "estimated"),
                ("estimated_capital_cost", "अनुमानित"),
            ]
            if p in prefix
        }
        basis = next(iter(bases)) if len(bases) == 1 else None
        if re.match(
            r"\s*(?:billion|trillion|crores|lakhs|bn\b|cr\b|mn\b|[.,]\d)",
            s[m.end() :],
            re.I,
        ):
            out["review"].append("ambiguous scale")
            continue
        if not basis:
            out["review"].append("unknown basis")
        out["amounts"].append(
            dict(
                amount=money(
                    m[2],
                    basis,
                    (m[3] or "unit").lower(),
                    "USD"
                    if currency in ("USD", "$")
                    else "EUR"
                    if currency in ("EUR", "€")
                    else "INR",
                    bool(re.search("about|approx|लगभग", prefix)),
                ),
                span=m.span(),
            )
        )
    s = " ".join(text.split())
    m = re.search(
        r"from\s+(\d{1,4}(?:\.\d{1,8})?)\s*%\s+to\s+(\d{1,4}(?:\.\d{1,8})?)\s*%",
        text,
        re.I,
    )
    if m:
        delta = (Decimal(m[2]) - Decimal(m[1])) * 100
        bps = re.search(r"(\d+)\s*(?:basis points?|bps)", s, re.I)
        if (
            abs(delta) > 500
            or (bps and abs(delta) != int(bps[1]))
            or (delta > 0 and re.search("cut|reduc", s, re.I))
            or (delta < 0 and re.search("rais|increase", s, re.I))
        ):
            out["review"].append("direction or magnitude")
        else:
            out["rate"] = dict(
                previous=m[1],
                current=m[2],
                unit="percent",
                change_bps=format(delta.normalize(), "f"),
                span=m.span(),
            )
    m = re.search(r"(?:effective|लागू)\s+(?:from\s+)?(\d{4}-\d\d-\d\d)", s, re.I)
    if m:
        try:
            out["effective_at"] = date.fromisoformat(m[1]).isoformat()
        except ValueError:
            out["review"].append("invalid effective date")
    obligations = set(
        m[0].casefold()
        for m in re.finditer(r"\b(may|shall|must)( not)?\b(?! \d)", s, re.I)
    )
    if len(obligations) == 1:
        out["obligation"] = obligations.pop()
    elif obligations:
        out["review"].append("multiple obligations")
    classes = r"(?:all banks|scheduled commercial banks|regional rural banks|cooperative banks)"
    clauses = list(
        re.finditer(r"\b(Except |excluding |other than )?(" + classes + r")\b", s, re.I)
    )
    groups = {m[2].casefold() for m in clauses if not m[1]}
    if len(groups) == 1:
        out["scope"] = groups.pop()
    elif groups:
        out["review"].append("multiple scopes")
    exclusions = {m[2].casefold() for m in clauses if m[1]}
    if exclusions:
        out["exceptions"] = sorted(exclusions)
    if re.search(
        r"\b(denies|rumour|unconfirmed|reportedly|proposal|speech|draft)\b", s, re.I
    ):
        out["review"].append("qualified statement")
    return out
