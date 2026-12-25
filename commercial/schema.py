"""Generate the same versioned contract used by the running application."""

import json
from .intelligence import FIELDS
from .gateway import Rule
from .store import ROOT


def event_schema():
    properties = {k: {"type": ["string", "null"]} for k in sorted(FIELDS)}
    for k in [
        "unknowns",
        "next_evidence",
        "projects",
        "exceptions",
        "evidence",
        "relationships",
    ]:
        properties[k] = {"type": ["array", "null"]}
    properties["claim_ids"] = {
        "type": "object",
        "additionalProperties": {"type": "string"},
    }
    properties.update(
        schema_version={"const": "2.0"},
        is_demo={"const": True},
        backfill={"type": "boolean"},
        revision={"type": "integer", "minimum": 1},
        rate={"type": ["object", "null"]},
        uncertainty_seconds={"type": ["integer", "null"]},
        amount={
            "type": ["object", "null"],
            "properties": {
                "value": {"type": "string"},
                "currency": {"type": "string"},
                "basis": {"type": "string"},
                "minor_units": {"type": ["integer", "null"]},
                "source_value": {"type": "string"},
                "source_unit": {"type": "string"},
                "approximate": {"type": "boolean"},
            },
        },
    )
    return {
        "title": "Permitted event fields",
        "description": "Only licensed fields appear. Missing fields must not be inferred.",
        "type": "object",
        "properties": properties,
        "additionalProperties": False,
        "minProperties": 1,
    }


def configure(app):
    default = app.openapi

    def schema():
        spec = default()
        if "securitySchemes" in spec["components"]:
            return spec
        spec["components"]["securitySchemes"] = {
            "testKey": {"type": "http", "scheme": "bearer"},
            "portal": {"type": "apiKey", "in": "cookie", "name": "pulse"},
        }
        spec["components"]["schemas"]["Decision"] = event_schema()
        for path, verbs in spec["paths"].items():
            for method, op in verbs.items():
                if path not in ["/health", "/v2/sandbox"]:
                    op["security"] = [{"testKey": []}, {"portal": []}]
                metered = path in ("/v2/events", "/v2/events/{eid}")
                op["x-rest-units"] = (
                    "1 per nonempty success, 0 on authorized retry or 304"
                    if metered
                    else "0"
                )
                if metered:
                    op.setdefault("parameters", []).extend(
                        [
                            {"name": name, "in": "header", "schema": {"type": "string"}}
                            for name in ["Idempotency-Key", "If-None-Match"]
                        ]
                    )
                    event = {"$ref": "#/components/schemas/Decision"}
                    op["responses"]["200"]["content"]["application/json"]["schema"] = (
                        event
                        if path.endswith("}")
                        else {
                            "type": "object",
                            "properties": {
                                "items": {"type": "array", "items": event},
                                "watermark": {"type": "string"},
                                "cursor": {"type": ["string", "null"]},
                            },
                        }
                    )
                if path == "/v2/stream":
                    op.setdefault("parameters", []).append(
                        {
                            "name": "Last-Event-ID",
                            "in": "header",
                            "schema": {"type": "string"},
                        }
                    )
                    op["responses"]["200"]["content"] = {
                        "text/event-stream": {"schema": {"type": "string"}}
                    }
                for status, label in [
                    (401, "Authentication required"),
                    (403, "Scope or plan restricted"),
                    (409, "Changed input or rights"),
                    (410, "Resync snapshot"),
                    (429, "Rate or billing quota reached"),
                ]:
                    op["responses"][str(status)] = {"description": label}
        return spec

    app.openapi = schema


if __name__ == "__main__":
    from .api import app
    from .demo import RAIL

    out = ROOT.parent / "docs"
    out.mkdir(exist_ok=True)
    for name, schema in {
        "openapi-v2": app.openapi(),
        "decision-v2": event_schema(),
        "subscription-v2": Rule.model_json_schema(),
        "rail-subscription": Rule(**RAIL).model_dump(exclude_none=True),
    }.items():
        (out / (name + ".json")).write_text(
            json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
        )
    print(len(app.openapi()["paths"]), "documented paths")
