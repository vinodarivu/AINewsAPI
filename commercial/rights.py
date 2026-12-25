"""Generate a deny-by-default register. No authorization flows from the v1 registry."""

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
uses = "collection processing storage snippets original_headlines derived_facts translation training internal_use api customer_display downstream replay cache media third_party".split()
urls = {
    "PIB": "https://www.pib.gov.in/ContentPage.aspx?menuid=132&reg=1&lang=1",
    "RBI": "https://www.rbi.org.in/Scripts/Disclaimer.aspx",
}


def matrix():
    reg = json.loads((ROOT / "registry.json").read_text("utf8"))
    return [
        dict(
            connector=k,
            publisher=p,
            document_kind=kind,
            evidence_url=urls.get(p, reg["publishers"][p][3]),
            version="2026-12-25.1",
            reviewer="engineering inventory only",
            legal_reviewer=None,
            decision="local_only",
            commercial_uses={u: False for u in uses},
            fields=[],
            channels=[],
            territories=[],
            customer_classes=[],
            attribution=reg["publishers"][p][0],
            expires=None,
            retention_deadline=None,
            revoked_at=None,
            restrictions="No commercial collection, transformation, display or delivery. Review publisher and embedded rights separately.",
        )
        for k, (p, kind, _, _) in reg["feeds"].items()
    ]


if __name__ == "__main__":
    (ROOT / "reports/source-rights.json").write_text(
        json.dumps(matrix(), indent=2) + "\n", "utf8"
    )
