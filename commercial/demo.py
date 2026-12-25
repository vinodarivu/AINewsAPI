from .accounts import rule
from .intelligence import record
from .store import require

RAIL = {
    "name": "India rail approvals",
    "filter": {
        "jurisdiction": ["IN"],
        "subject": ["rail"],
        "stage": ["approved", "awarded"],
        "authority_level": ["primary_record"],
        "amount": {"currency": "INR", "min_inclusive": "10000000000"},
    },
    "delivery": ["sse"],
}


def seed(t, desk):
    rule(
        t,
        RAIL
        if desk == "rail"
        else {"name": "Desk watch", "filter": {"subject": [desk]}, "delivery": ["sse"]},
    )
    record(t, "board:A", "E1", "proposed", "1000")
    record(t, "board:B", "E1", "approved", "1000")
    record(t, "mirror:B-copy", "E1", "approved", "1000", origin="board:B")
    if desk != "rail":
        expand(t)


def expand(t):
    record(
        t,
        "bank:M1",
        "M1",
        "announced",
        subject="rates",
        scope="scheduled commercial banks",
        instrument="repo",
        rate={
            "previous": "6.50",
            "current": "6.25",
            "unit": "percent",
            "change_bps": -25,
        },
        effective_at="2030-04-02",
        exceptions=[],
    )
    record(
        t,
        "regulator:N1",
        "N1",
        "draft",
        subject="rules",
        scope="all banks",
        obligation="may",
    )
    record(
        t,
        "regulator:N2",
        "N1",
        "binding",
        subject="rules",
        scope="scheduled commercial banks",
        obligation="shall",
        effective_at="2030-05-01",
        exceptions=["regional rural banks"],
    )


def advance(t, step):
    if step == "correction":
        return record(
            t, "board:B", "E1", "correction", "950", action="approved", corrects="E1.v2"
        )
    if step == "tender":
        return record(t, "board:T", "E1", "tender", "870")
    if step == "award":
        return record(
            t, "board:C", "E2", "awarded", "1250", contractor="Fictional Amber Rail Ltd"
        )
    if step == "withdrawal":
        return record(t, "board:C", "E2", "withdrawn")
    if step == "desks":
        expand(t)
        return "desks"
    if step == "outage":
        return t.put(
            "incident",
            "bank",
            dict(source="bank", status="blocked", at=t.at, outcome=None),
        )
    require(False, 422, "unknown_step")
