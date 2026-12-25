"""Evidence admission, exact amounts and deterministic public projections."""

import re
import unicodedata
from datetime import datetime
from decimal import Decimal
from .store import require, uid, canonical, hashof, utc

FIELDS = set(
    "schema_version is_demo event_id revision kind stage previous_stage subject jurisdiction institution sector authority_level language amount awardee unknowns next_evidence evidence correction_of precision source_published_at first_seen_at detail_at validated_at available_at backfill projects execution authorization editorial instrument decision_type scope effective_at exceptions obligation rate relationships merged_into uncertainty_seconds source_timezone raw_time index_at last_absent_at reference valid_from certainty".split()
)
FIELDS.update(
    {
        "relevance",
        "geography",
        "claim_ids",
        "document_version",
        "recorded_from",
        "policy_version",
    }
)
FREE = {
    "correction",
    "withdrawal",
    "repair",
    "clarification",
    "evidence",
    "translation",
}
SOURCES = {"board", "mirror", "bank", "regulator"}


def grant(t, source, fields=None, uses=None, expiry=None):
    require(source in SOURCES, 403, "local_only")
    version = uid()
    row = dict(
        version=version,
        reviewer="synthetic fixture owner",
        document="demo",
        evidence_url="urn:pulsewire:demo:" + source,
        attribution=source,
        territory="IN",
        customer_class="test_internal",
        fields=sorted(FIELDS if fields is None else fields),
        uses=uses
        if uses is not None
        else ["api", "replay", "display", "sse", "webhook"],
        starts=t.at,
        expires=expiry,
        retention_until=expiry,
    )
    t.put("rights", source, row)
    t.put("policies", version, row, source, True)


def allowed(t, source, when, use):
    p = t.get("rights", source)
    if (
        not p
        or when < p["starts"]
        or use not in p["uses"]
        or p["customer_class"] != "test_internal"
        or p["territory"] != "IN"
    ):
        return set()
    if any(x and x <= max(t.at, when) for x in (p["expires"], p["retention_until"])):
        return set()
    return set(p["fields"]) & FIELDS


def project(t, r, use="api", when=None):
    if (
        not r
        or not r.get("available_at")
        or t.get("config", "account")["status"] not in ("active", "grace")
    ):
        return {}
    when = when or t.at
    origin = r["_origin"]
    fields = (
        allowed(t, origin, when, use)
        & allowed(t, origin, when, "api")
        & set(r["_allowed"])
    )
    if use not in r.get("_uses", ["api", "replay", "display", "sse", "webhook"]):
        return {}
    if getattr(t, "display", False):
        fields &= allowed(t, origin, when, "display")
    if when < t.at:
        fields &= allowed(t, origin, when, "replay")
    if not fields:
        return {}
    d = {k: r[k] for k in fields if k in r}
    if "evidence" not in d:
        for field in (
            "claim_ids",
            "reference",
            "document_version",
            "policy_version",
            "relationships",
        ):
            d.pop(field, None)
    if "evidence" in d:
        if "claim_ids" in d:
            d["claim_ids"] = {k: v for k, v in d["claim_ids"].items() if k in d}
        if "awardee" not in d:
            d.pop("relationships", None)

        def permitted(e):
            source = e["source"]
            uses = {use, "api"}
            if getattr(t, "display", False):
                uses.add("display")
            if when < t.at:
                uses.add("replay")
            return all("evidence" in allowed(t, source, e["observed"], u) for u in uses)

        d["evidence"] = [e for e in r["evidence"] if permitted(e)]
        for e in t.all("support", r["_id"]):
            if e["observed"] <= when and permitted(e):
                d["evidence"].append(e)
    return d


def money(raw, basis, unit="crore", currency="INR", approximate=False):
    raw = "".join(str(unicodedata.decimal(c, c)) for c in str(raw))
    require(
        re.fullmatch(
            r"(?:\d{1,15}|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d\d)+,\d{3})(?:\.\d{1,8})?",
            raw,
        )
        and len(raw) < 24,
        422,
        "ambiguous_amount",
    )
    scale = {
        "crore": 10000000,
        "करोड़": 10000000,
        "lakh": 100000,
        "लाख": 100000,
        "unit": 1,
        "million": 1000000,
    }
    require(unit in scale and currency in ("INR", "USD", "EUR"), 422, "unknown_unit")
    v = Decimal(raw.replace(",", "")) * scale[unit]
    return dict(
        source_value=raw,
        source_unit=unit,
        value=format(v.normalize(), "f"),
        currency=currency,
        basis=basis,
        minor_units=int(v * 100) if v * 100 == int(v * 100) else None,
        approximate=approximate,
    )


def matches(d, f):
    if not d:
        return False
    for k, v in f.items():
        if v is None or v == [] or v == "":
            continue
        if k == "amount":
            a = d.get("amount")
            if (
                not a
                or any(v.get(key) and a[key] != v[key] for key in ("basis", "currency"))
                or Decimal(a["value"]) < Decimal(v.get("min_inclusive") or "0")
            ):
                return False
        elif k in ("since", "until"):
            if not d.get("available_at") or (
                d["available_at"] < v if k == "since" else d["available_at"] > v
            ):
                return False
        else:
            field = {
                "region": "jurisdiction",
                "entity": "awardee",
                "evidence": "authority_level",
            }.get(k, k)
            if str(d.get(field) or "").casefold() not in [
                str(x).casefold() for x in (v if isinstance(v, list) else [v])
            ]:
                return False
    return True


def record(
    t,
    doc,
    event,
    label,
    amount_crore=None,
    origin=None,
    contractor=None,
    action=None,
    corrects=None,
    **x,
):
    """Accept normalized, trusted synthetic documents only. No customer ingest endpoint."""
    source = doc.split(":")[0]
    root = (origin or doc).split(":")[0]
    require(
        source in SOURCES and root in SOURCES and root != "mirror", 403, "local_only"
    )
    prev = t.get("head", event)
    old = t.get("revision", prev) if prev else None
    stage = action or label
    kind = {
        "correction": "correction",
        "withdrawn": "withdrawal",
        "repair": "repair",
        "clarification": "clarification",
    }.get(label, "stage_changed" if old else "decision")
    if kind in FREE:
        require(old and (not corrects or corrects == prev), 409, "stale_parent")
        require(root == old["_origin"], 409, "different_authority")
        if label in ("correction", "repair", "clarification") and not action:
            stage = old["stage"]
    amount = (
        money(
            amount_crore,
            x.get("basis")
            or {
                "awarded": "signed_award",
                "tender": "tender_value",
                "funded": "approved_ceiling",
            }.get(stage, "estimated_capital_cost"),
            approximate=x.get("approximate", False),
        )
        if amount_crore is not None
        else None
    )
    if label == "repair":
        amount = old["amount"]
    if contractor and stage != "awarded":
        contractor = None
    if stage == "awarded" and (
        not contractor or not amount or amount["basis"] != "signed_award"
    ):
        t.audit("held", reason="award evidence incomplete")
        return None
    subject = x.get("subject", "rail")
    language = x.get("language", "en")
    facts = dict(
        stage=stage,
        subject=subject,
        amount=amount,
        awardee=contractor,
        **{
            k: x.get(k)
            for k in (
                "rate",
                "obligation",
                "scope",
                "exceptions",
                "effective_at",
                "instrument",
                "merged_into",
            )
        },
    )
    evidence = dict(
        source=source,
        origin=origin or doc,
        document=doc,
        language=language,
        locator=x.get("locator", "decision 1"),
        type="primary_record" if not origin else "copy",
        observed=t.at,
    )
    version = hashof(
        canonical([doc, event, facts, language, label, x.get("version_ref")])
    )
    if t.get("document", version):
        return None
    t.put("document", version, dict(evidence=evidence, facts=facts), event, True)
    if (
        old
        and old["_origin"] == root
        and all(old.get(k) == v for k, v in facts.items())
    ):
        t.put("support", version, evidence, prev, True)
        return None
    if origin or (
        old
        and (
            old["_origin"] != root
            or (old["stage"] == stage and kind not in FREE and not x.get("amended"))
        )
    ):
        t.audit("held", reason="unresolved conflict", document=version)
        return None
    revision = old["revision"] + 1 if old else 1
    key = f"{event}.v{revision}"
    stamp = x.get("published", t.at)
    precision = x.get("precision", "exact")
    if stamp and len(stamp) == 10:
        precision = "day"
    if stamp:
        parsed = datetime.fromisoformat(stamp)
        if precision == "day":
            if stamp > t.at[:10]:
                t.audit("held", reason="future day")
                return None
        elif not parsed.tzinfo or utc(parsed) > t.at:
            t.audit("held", reason="invalid or future clock")
            return None
        else:
            stamp = utc(parsed)
    institution = {
        "board": "Fictional Northport Infrastructure Board",
        "bank": "Fictional Meridian Bank",
        "regulator": "Fictional Markets Council",
    }[root]
    projects = x.get("projects", [event + "-P"] if root == "board" else [])
    next_step = {
        "approved": "tender_notice",
        "tender": "award_notice",
        "awarded": "execution_order",
        "proposed": "approval",
        "draft": "final_order",
    }
    terms = t.get("rights", root, {})
    r = dict(
        **facts,
        _uses=terms.get("uses", []),
        policy_version=terms.get("version"),
        document_version=version,
        claim_ids={
            k: hashof(canonical([key, k, v]))[:24]
            for k, v in facts.items()
            if v is not None
        },
        recorded_from=None,
        relevance="direct" if contractor else "sector_only",
        geography=x.get("geography"),
        _id=key,
        _origin=root,
        _allowed=sorted(
            allowed(t, root, t.at, "api") & allowed(t, source, t.at, "api")
        ),
        schema_version="2.0",
        is_demo=True,
        event_id=event,
        revision=revision,
        kind=kind,
        previous_stage=old["stage"] if old else None,
        reference=doc,
        jurisdiction="IN",
        institution=institution,
        sector={
            "board": "Infrastructure",
            "bank": "Banking",
            "regulator": "Regulation",
        }[root],
        authority_level="primary_record",
        decision_type=subject,
        language=language,
        unknowns=(["amount_disbursed"] + ([] if contractor else ["contract_award"]))
        if root == "board"
        else x.get("unknowns", []),
        next_evidence=[next_step[stage]] if stage in next_step else [],
        evidence=[evidence],
        correction_of=prev if kind in FREE else None,
        precision=precision,
        source_published_at=stamp,
        raw_time=x.get("raw_time", stamp),
        source_timezone=x.get("timezone", "UTC"),
        uncertainty_seconds={"minute": 60, "day": 86400}.get(precision),
        first_seen_at=old["first_seen_at"] if old else t.at,
        index_at=x.get("index_at"),
        last_absent_at=x.get("last_absent_at"),
        detail_at=x.get("detail_at", t.at),
        validated_at=t.at,
        available_at=None,
        backfill=x.get("backfill", False),
        projects=projects,
        authorization=stage
        if stage in ("approved", "proposed", "withdrawn", "stayed")
        else None,
        execution=stage
        if stage in ("tender", "awarded", "executing", "commissioned")
        else None,
        editorial=kind,
        certainty="attributed",
        valid_from=x.get("effective_at"),
        relationships=[
            dict(party=contractor, role="direct_awardee", document=doc, as_of=t.at)
        ]
        if contractor
        else [],
    )
    require(
        t.sql("select count(*) from records where org=:o and bucket='outbox'").scalar()
        < 5000,
        503,
        "queue_full",
    )
    t.put("revision", key, r, event, True)
    t.put("head", event, key)
    t.put("outbox", key, dict(at=t.at, priority=kind in FREE), event, True)
    return key


def changes(items):
    result = []
    previous = {}
    for d in items:
        for field in sorted(
            set(d)
            & set(
                "stage awardee amount rate obligation exceptions scope effective_at merged_into evidence".split()
            )
        ):
            if d[field] != previous.get(field):
                result.append(
                    dict(
                        field=field,
                        old=previous.get(field),
                        new=d[field],
                        reason=d.get("kind"),
                        revision=d.get("revision"),
                        certainty=d.get("certainty"),
                        effective_at=d.get("effective_at"),
                        evidence=d.get("evidence"),
                    )
                )
        previous = d
    return result
