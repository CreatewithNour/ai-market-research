"""Read-only skill worklists and validation of analyst annotations."""

import re
from collections import Counter
from typing import Literal

from pydantic import Field

from .consistency import check_support
from .models import Contract, Name, Record
from .store import sql

# Expressions identify candidate spans only. They never assign truth or sentiment.
RULES = {
    "product-intelligence": (
        {"product", "web"},
        {
            "measurement": r"\b\d+(?:[.,]\d+)?\s*(?:cm|mm|inches|kg|lb|liters|oz)\b",
            "claim": r"\b(?:guarantees?|prevents?|always|never|waterproof)\b",
            "variant": r"\b(?:model|sku|variant|size)\b",
        },
    ),
    "competitor-intelligence": (
        {"competitor"},
        {
            "price": r"(?:USD|EUR|GBP|[$€£])\s*\d+(?:[.,]\d+)?",
            "terms": r"\b(?:shipping|returns?|refunds?|warranty|guarantee)\b",
            "offer": r"\b(?:discount|bundle|bonus|free)\b|\d+%",
        },
    ),
    "customer-review-research": (
        {"review"},
        {
            "rating": r"\b[1-5]\s*(?:/5|stars?\b)",
            "disclosure": r"\b(?:incentivized|sponsored|gifted|free sample)\b",
            "contrast": r"\b(?:but|although|however|pero|mais)\b",
            "failure": r"\b(?:broke|tore|failed|jammed)\b",
        },
    ),
    "community-research": (
        {"community"},
        {
            "question": r"[?¿]",
            "workaround": r"\b(?:instead|tried|workaround|used to)\b",
            "recommendation": r"\b(?:recommend|suggest|advice)\b",
        },
    ),
    "social-media-research": (
        {"social"},
        {
            "question": r"[?¿]",
            "shipping": r"\b(?:shipping|delivery|ship)\b",
            "price": r"\b(?:price|cost|how much)\b",
            "disclosure": r"#(?:ad|sponsored|affiliate)\b",
            "demo": r"\b(?:demo|show|demonstrate)\b",
        },
    ),
    "advertising-intelligence": (
        {"ad"},
        {
            "cta": r"\b(?:shop now|learn more|buy now|order now)\b",
            "offer": r"\d+%|\b(?:free shipping|bundle|discount)\b",
            "proof_language": r"\b(?:tested|proven|rated|certified)\b",
        },
    ),
    "search-intelligence": (
        {"search"},
        {
            "informational": r"\b(?:how|what|why|cómo|comment)\b",
            "commercial": r"\b(?:best|price|top)\b",
            "transactional": r"\b(?:buy|order|comprar|acheter)\b",
            "comparison": r"\b(?:vs|versus|compare)\b",
            "validation": r"\b(?:reviews?|legit|worth it)\b",
            "alternative": r"\balternatives?\b",
            "problem": r"\b(?:fix|prevent|avoid)\b",
            "navigational": r"\b(?:login|official site)\b",
        },
    ),
}
DIRECTOR = "research-director"
CUSTOMER_TYPES = {"review", "support", "community", "social", "interview", "survey"}
VOC = "voice-of-customer"
INSIGHT = "consumer-insight"
RULES[VOC] = (
    CUSTOMER_TYPES,
    {"question": r"[?¿]", "expression": r"\b(?:but|feel|wish|love|hate|pero|mais)\b"},
)
RULES[INSIGHT] = (
    CUSTOMER_TYPES,
    {
        "constraint": r"\b(?:but|instead|jammed|short|cannot|too|pero|mais)\b",
        "desired_progress": r"\b(?:want|need|wish|prefer|prefiero)\b",
    },
)
FINAL_SKILLS = ("research-validation", "research-brief")
for final in FINAL_SKILLS:
    RULES[final] = (
        set().union(*(categories for categories, _ in RULES.values()), {"other"}),
        {"review_context": r"\b(?:but|claim|instead|jammed|always|never)\b"},
    )
NAMES = [DIRECTOR, *RULES]


class Annotation(Contract):
    evidence_id: Name
    span: str = Field(min_length=1, max_length=200, pattern=r"\S")
    field: Name
    assessment: Name
    classification: Literal[
        "observation",
        "claim",
        "experience",
        "interpretation",
        "hypothesis",
        "contradiction",
    ]
    confidence: Literal["low", "medium"]
    rationale: Name


class Analysis(Contract):
    run: Name
    skill: Name
    synthetic: bool
    annotations: list[Annotation]
    gaps: list[Name]


def eligible(skill, r):
    if skill == DIRECTOR:
        return True
    if skill == "product-intelligence" and r.relation in {
        "direct",
        "indirect",
        "alternative",
        "similar",
    }:
        return False
    if skill == "competitor-intelligence" and r.relation in {
        "direct",
        "indirect",
        "alternative",
    }:
        return True
    return r.category in RULES[skill][0]


def worklist(c, run, req, skill, plan, analysis=None):
    rows = sql(
        c,
        """SELECT id,body,kind,related,collected FROM evidence
        JOIN observations ON evidence=id WHERE run=? ORDER BY collected,id""",
        run,
    )
    originals = {}
    excluded = []
    coverage = Counter()
    for eid, body, kind, related, collected in rows:
        record = Record.model_validate_json(body)
        if record.synthetic != req.synthetic:
            raise ValueError("Mixed data")
        if not eligible(skill, record):
            continue
        if kind != "original":
            excluded.append({"id": eid, "reason": kind, "related": related})
            continue
        originals[eid] = (record, collected)
        coverage[record.category] += 1
    result = {
        "run": run,
        "skill": skill,
        "synthetic": req.synthetic,
        "market": req.market,
        "product": req.product,
        "variant": req.variant,
        "language": req.language,
        "coverage": dict(coverage),
        "excluded": excluded,
        "gaps": [],
        "status": "awaiting review" if originals else "missing evidence",
    }
    if not originals:
        result["gaps"].append("No eligible original records")
    if any(r.relation == "unknown" for r, _ in originals.values()):
        result["gaps"].append("Unresolved product relationships")
    if skill == DIRECTOR:
        matrix = {
            name: [eid for eid, (r, _) in originals.items() if eligible(name, r)]
            for name in RULES
        }
        result.update(
            plan=plan,
            source_matrix=matrix,
            saturation="unassessed",
            profile=req.profile,
            max_records=req.max_records,
            context=req.context,
        )
        result["gaps"].extend(name for name, ids in matrix.items() if not ids)
        if not any(
            r.category == "product" and r.relation == "exact"
            for r, _ in originals.values()
        ):
            result["gaps"].append("No exact product document")
    else:
        result["evidence"] = []
        for eid, (r, collected) in originals.items():
            cues = {}
            for label, pattern in RULES[skill][1].items():
                matches = [
                    m.group() for m in re.finditer(pattern, r.text, re.IGNORECASE)
                ]
                if matches:
                    cues[label] = matches[:10]
            result["evidence"].append(
                {
                    "id": eid,
                    "record": r.model_dump(mode="json"),
                    "collected_unix": collected,
                    "candidate_cues": cues,
                }
            )
    if analysis is not None:
        report = Analysis.model_validate_json(analysis.read_bytes())
        if (report.run, report.skill, report.synthetic) != (run, skill, req.synthetic):
            raise ValueError("Scope mismatch")
        if not report.annotations and not report.gaps:
            raise ValueError("Empty assessment")
        checked = []
        for note in report.annotations:
            if note.evidence_id not in originals:
                raise ValueError("Invalid citation")
            record = originals[note.evidence_id][0]
            if note.span not in record.text:
                raise ValueError("Inexact span")
            check_support(note.span, note.assessment, note.field, note.classification)
            checked.append(
                {
                    **note.model_dump(),
                    "relation": record.relation,
                    "source": record.source,
                    "rights": record.rights,
                }
            )
        return {
            "run": run,
            "skill": skill,
            "synthetic": req.synthetic,
            "citation_check": "passed",
            "annotations": checked,
            "gaps": result["gaps"] + report.gaps,
        }
    return result
