"""Research validation, private briefs and rights-filtered handoff."""

import json
import re
from collections import Counter
from datetime import UTC, date, datetime
from hashlib import sha256
from io import BytesIO
from typing import Literal
from zipfile import ZIP_DEFLATED, ZipFile

from pydantic import Field, model_validator

from .consistency import check_support
from .customers import build_bank
from .models import Contract, Name, Record
from .skills import NAMES, Analysis, worklist
from .store import digest, sql

TITLES = [
    "Executive research summary",
    "Research objectives",
    "Research methodology",
    "Product identity",
    "Product specifications",
    "Product features",
    "Product benefits and supporting evidence",
    "Product mechanisms",
    "Product limitations",
    "Product claim validation",
    "Market overview",
    "Competitor intelligence",
    "Competitor pricing analysis",
    "Competitor offer analysis",
    "Competitor advertising analysis",
    "Market sophistication signals",
    "Customer research overview",
    "Customer reviews analysis",
    "Customer situations",
    "Customer segment hypotheses",
    "Customer pain points",
    "Customer frustrations",
    "Customer desires",
    "Mass desire hypotheses",
    "Customer fears",
    "Customer purchase motivations",
    "Customer purchase triggers",
    "Customer objections",
    "Customer buying criteria",
    "Current customer solutions",
    "Failed customer solutions",
    "Jobs-to-be-Done",
    "Desired customer transformations",
    "Voice of Customer analysis",
    "Customer vocabulary",
    "Customer emotional expressions",
    "Frequently asked customer questions",
    "Search intelligence",
    "Research-supported marketing opportunities",
    "Research contradictions",
    "Evidence quality",
    "Research limitations",
    "Missing information",
    "Research sources",
    "Research coverage and cost report",
]

TOPICS = {
    5: "specification measurement material dimensions",
    6: "feature",
    7: "benefit",
    8: "mechanism",
    9: "limitation barrier",
    10: "claim",
    11: "market",
    13: "price pricing",
    14: "offer",
    15: "advertising hook cta",
    16: "sophistication",
    19: "situation",
    20: "segment",
    21: "pain problem",
    22: "frustration",
    23: "desire",
    24: "mass_desire_hypothesis",
    25: "fear",
    26: "motivation",
    27: "trigger",
    28: "objection",
    29: "criterion",
    30: "alternative habit",
    31: "failed_solution",
    32: "functional_job social_job emotional_job push pull anxiety",
    33: "transformation desired_situation current_emotion desired_emotion expected_contribution",
    35: "vocabulary",
    36: "emotion",
    37: "question",
    38: "search intent",
    39: "opportunity",
    40: "contradiction",
    42: "minority_risk proof_needed",
}
INDEX = {k: i for i, words in TOPICS.items() for k in words.split()}
DEFAULT = {
    "product": 10,
    "web": 10,
    "competitor": 12,
    "review": 18,
    "ad": 15,
    "search": 38,
    "other": 11,
}


class Source(Contract):
    category: Name
    source: Name
    relation: Name
    language: Name
    published: date | None
    rights: Literal["internal", "redistributable"]


class Finding(Contract):
    evidence_id: Name
    field: Name
    assessment: Name
    classification: Literal[
        "claim",
        "experience",
        "observation",
        "interpretation",
        "hypothesis",
        "contradiction",
    ]
    confidence: Literal["low", "medium"]
    rationale: Name
    span: str = Field(min_length=1, max_length=500)
    section: int = Field(ge=1, le=45)


class Section(Contract):
    title: Name
    summary: str
    finding_ids: list[str]


class Package(Contract):
    schema_version: Literal["1.0"]
    package_id: Name
    project_id: Name
    product_id: Name
    research_version: Name
    generated_at: datetime
    target_market: Name
    target_language: Name
    synthetic: bool
    audience: Literal["private", "handoff"]
    quality_status: Literal["blocked", "limited", "needs_review"]
    usage_restrictions: list[str]
    evidence: dict[str, Source]
    findings: dict[str, Finding]
    sections: list[Section] = Field(min_length=45, max_length=45)
    coverage: dict[str, int]
    costs: dict[str, int]
    gaps: list[str]
    limitations: list[str]
    contradictions: dict[str, list[str]]

    @model_validator(mode="after")
    def integrity(self):
        if [s.title for s in self.sections] != TITLES:
            raise ValueError("Invalid headings")
        if self.audience == "handoff" and (
            self.quality_status == "blocked"
            or not self.findings
            or any(e.rights != "redistributable" for e in self.evidence.values())
        ):
            raise ValueError("Release blocked")
        expected = digest(
            [
                self.research_version,
                self.audience == "handoff",
                sorted(self.findings),
                sorted(self.evidence),
                self.costs,
                self.gaps,
                self.limitations,
            ]
        )
        if self.package_id != expected or self.coverage != dict(
            Counter(e.category for e in self.evidence.values())
        ):
            raise ValueError("Invalid identity or coverage")
        linked = set()
        for i, s in enumerate(self.sections, 1):
            for fid in s.finding_ids:
                f = self.findings.get(fid)
                if (
                    not f
                    or f.section != i
                    or f.evidence_id not in self.evidence
                    or digest(f.model_dump()) != fid
                ):
                    raise ValueError("Invalid finding")
                check_support(f.span, f.assessment, f.field, f.classification)
                linked.add(fid)
        if linked != self.findings.keys() or self.contradictions != conflicts(
            self.findings
        ):
            raise ValueError("Unlinked findings")
        return self


def conflicts(findings):
    return {
        key: [
            other
            for other, r in sorted(findings.items())
            if r.field == f.field and other != key
        ]
        for key, f in findings.items()
        if f.classification == "contradiction"
    }


def compile_report(c, run, req, analyses=(), coding=None, handoff=False):
    evidence = {}
    excluded = Counter()
    for eid, body, kind in sql(
        c,
        "SELECT id,body,kind FROM evidence JOIN observations ON evidence=id WHERE run=? ORDER BY id",
        run,
    ):
        r = Record.model_validate_json(body)
        if (
            r.synthetic != req.synthetic
            or digest([req.project, json.loads(body)]) != eid
        ):
            raise ValueError("Evidence mismatch")
        if kind != "original":
            excluded[kind] += 1
        elif handoff and r.rights != "redistributable":
            excluded["restricted"] += 1
        else:
            evidence[eid] = Source.model_validate(
                r.model_dump(include=set(Source.model_fields))
            )
    findings = {}
    gaps = []
    limitations = [
        "Offline sample. No population estimates or independently verified product facts.",
        "Semantic and permission review required before use.",
    ]
    if req.synthetic:
        limitations.append("Synthetic demonstration only. No real customer findings.")

    def add(eid, field, assessment, classification, confidence, rationale, span):
        if eid not in evidence:
            if (
                classification == "contradiction"
                or field.strip().casefold() == "contradiction"
            ):
                raise ValueError("Restricted unresolved contradiction")
            return
        src = evidence[eid]
        field = field.strip().casefold()
        if re.sub(r"[ -]+", "_", field) in {
            "segment",
            "persona",
            "customer_persona",
            "creative_style_recommendation",
            "customer_segment",
            "target_audience",
            "market_sophistication",
            "awareness_level",
            "marketing_angle",
            "value_proposition",
            "ad_copy",
            "product_selection",
            "offer_strategy",
            "opportunity",
            "awareness",
            "sophistication",
            "mass_desire_hypothesis",
            "creative_style",
            "targeting",
            "strategy",
            "positioning_strategy",
            "benefit_priority",
            "profitability_verdict",
        }:
            gaps.append("Strategic annotation withheld for scope review.")
            return
        section = INDEX.get(field, DEFAULT.get(src.category, 34))
        if classification == "contradiction" or field == "contradiction":
            section, classification = 40, "contradiction"
        elif classification == "claim":
            section = 10
        # Keep rival experiences out of the target product review section.
        if (
            17 <= section <= 37
            and src.category == "review"
            and src.relation in {"direct", "indirect", "alternative"}
        ):
            section = 12
        if section in (20, 24, 39):
            classification = "hypothesis"
        if section in range(5, 11) and src.relation != "exact":
            section = (
                12 if src.relation in ("direct", "indirect", "alternative") else 11
            )
        finding = Finding(
            evidence_id=eid,
            field=field,
            assessment=assessment,
            classification=classification,
            confidence=confidence,
            rationale=rationale,
            span=span,
            section=section,
        )
        findings[digest(finding.model_dump())] = finding

    for path in analyses:
        report = Analysis.model_validate_json(path.read_bytes())
        if report.skill not in NAMES:
            raise ValueError("Unknown skill")
        checked = worklist(c, run, req, report.skill, {}, path)
        if not handoff:
            gaps.extend(report.gaps)
        elif report.gaps:
            gaps.append(f"{len(report.gaps)} private analyst gaps require review.")
        for note in checked["annotations"]:
            add(
                *(
                    note[k]
                    for k in (
                        "evidence_id",
                        "field",
                        "assessment",
                        "classification",
                        "confidence",
                        "rationale",
                        "span",
                    )
                )
            )
    bank = build_bank(c, run, req, coding)
    if bank["review_flags"]:
        gaps.append("Legacy opportunity annotations withheld for scope review.")
    for code in bank["interpretations"]:
        args = code["confidence"], code["rationale"], code["span"]
        add(code["evidence_id"], code["field"], code["theme"], "interpretation", *args)
    counts = Counter(e.category for e in evidence.values())
    if excluded:
        limitations.append(f"Excluded records by reason {dict(excluded)}.")
    if any(e.relation == "unknown" for e in evidence.values()):
        gaps.append("Unresolved product relationships.")
    if any(not e.published for e in evidence.values()):
        gaps.append("Publication dates missing.")
    if not any(
        e.category == "product" and e.relation == "exact" for e in evidence.values()
    ):
        gaps.append("No exact product document.")
    if len({s.source for s in evidence.values()}) < 2:
        gaps.append("Insufficient source diversity.")
    if bank["unreviewed"]:
        gaps.append("Customer coding incomplete.")
    if sql(c, "SELECT count(*) FROM jobs WHERE run=? AND cursor<total", run).scalar():
        gaps.append("Incomplete import jobs.")
    costs = dict(
        sql(
            c,
            "SELECT count(*) requests,coalesce(sum(actual),0) spent_micro_usd,coalesce(sum(case when actual is null then estimate end),0) held_micro_usd FROM ledger WHERE run=?",
            run,
        )
        .mappings()
        .one()
    )
    if costs["held_micro_usd"]:
        gaps.append("Outstanding cost reservations.")
    disputes = conflicts(findings)
    if disputes:
        gaps.append(
            "Resolve flagged contradictions by date, variant, geography and use case."
        )
    by_section = {
        i: [k for k, f in findings.items() if f.section == i] for i in range(1, 46)
    }
    missing = [
        TITLES[i - 1]
        for i in range(5, 40)
        if i not in (17, 20, 24, 39) and not by_section[i]
    ]
    gaps.extend("No supported entry for " + title for title in missing)
    status = (
        "blocked"
        if not findings
        else "limited"
        if gaps or req.synthetic
        else "needs_review"
    )
    summary = {
        1: f"{len(findings)} annotated findings from {len(evidence)} eligible records. Status {status}.",
        2: f"Investigate the selected product in {req.market} using {req.language} evidence.",
        3: "Authorized offline records, duplicate screening and exact-span citation checks. Interpretation requires review.",
        4: f"Requested product {req.product or 'unresolved'} (identity unverified).",
        17: f"{sum(r['evidence_id'] in evidence for r in bank['bank'])} eligible customer records.",
        20: "Reserved for Repo 2. See observed situations and buying criteria.",
        24: "No population-level desire classification is assigned.",
        39: "Reserved for Repo 2. See unanswered research questions in section 43.",
        40: f"{len(disputes)} flagged contradictions. Absence of flags does not establish agreement.",
        41: f"{len({e.source for e in evidence.values()})} distinct source labels. Independence unverified.",
        42: " ".join(limitations),
        43: " ".join(gaps) or "No automatic gap flags.",
        44: ", ".join(sorted({e.source for e in evidence.values()}))
        or "No eligible sources.",
        45: f"Coverage {dict(counts)}. Run ledger {costs}.",
    }
    sections = [
        Section(
            title=title,
            summary=summary.get(
                i,
                "Annotated evidence follows."
                if by_section[i]
                else "Insufficient annotated evidence.",
            ),
            finding_ids=by_section[i],
        )
        for i, title in enumerate(TITLES, 1)
    ]
    return Package(
        schema_version="1.0",
        package_id=digest(
            [run, handoff, sorted(findings), sorted(evidence), costs, gaps, limitations]
        ),
        project_id=digest(req.project),
        product_id=digest([req.project, req.product or str(req.url), req.variant]),
        research_version=run,
        generated_at=datetime.now(UTC),
        target_market=req.market,
        target_language=req.language,
        synthetic=req.synthetic,
        audience="handoff" if handoff else "private",
        quality_status=status,
        usage_restrictions=["Research only. No testimonial permission."]
        + (["Do not use in production."] if req.synthetic else []),
        evidence=evidence,
        findings=findings,
        sections=sections,
        coverage=dict(counts),
        costs=costs,
        gaps=gaps,
        limitations=limitations,
        contradictions=disputes,
    )


def safe(text):
    return re.sub(r"([^\w\s])", r"\\\1", " ".join(text.split()))


def markdown(p):
    lines = [
        "# Research brief",
        f"{'SYNTHETIC' if p.synthetic else 'REVIEW REQUIRED'} · {p.audience} · {p.quality_status}",
        *p.usage_restrictions,
    ]
    for i, section in enumerate(p.sections, 1):
        lines.extend([f"## {i}. {section.title}", safe(section.summary)])
        for fid in section.finding_ids:
            f = p.findings[fid]
            e = p.evidence[f.evidence_id]
            lines.append(
                f"- **{f.classification}** ({f.confidence} confidence, {safe(e.relation)}) {safe(f.assessment)} — {safe(f.rationale)} [{f.evidence_id}]"
            )
    return "\n\n".join(lines) + "\n"


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2).encode()


def files(package):
    data = package.model_dump(mode="json")
    result = {
        "research-package.v1.json": encode(data),
        "research-brief.md": markdown(package).encode(),
        "research-brief.json": encode(
            {
                k: data[k]
                for k in (
                    "package_id",
                    "synthetic",
                    "sections",
                    "quality_status",
                    "usage_restrictions",
                )
            }
        ),
        "evidence/evidence-index.json": encode(data["evidence"]),
        "validation/quality-report.json": encode(
            {
                k: data[k]
                for k in (
                    "quality_status",
                    "coverage",
                    "costs",
                    "gaps",
                    "limitations",
                    "contradictions",
                )
            }
        ),
    }
    for domain, indices in {
        "product": range(4, 11),
        "market": [11, 16, 38],
        "competitors": range(12, 16),
        "customers": range(17, 34),
        "voice-of-customer": range(34, 38),
    }.items():
        ids = [fid for i in indices for fid in package.sections[i - 1].finding_ids]
        if ids:
            result[f"{domain}/index.json"] = encode(ids)
    voc = [
        {
            "voc_id": digest([package.product_id, f.evidence_id]),
            "evidence_id": f.evidence_id,
            "finding_id": fid,
            "span": f.span,
            "testimonial_authorized": False,
        }
        for fid, f in sorted(package.findings.items())
        if package.evidence[f.evidence_id].category
        in {"review", "community", "social", "interview", "survey", "support"}
        and f.section != 39
    ]
    if voc:
        result["voice-of-customer/voc-bank.json"] = encode(voc)
    result["manifest.json"] = encode(
        {
            "schema_version": "1.0",
            "package_id": package.package_id,
            "synthetic": package.synthetic,
            "sha256": {k: sha256(v).hexdigest() for k, v in result.items()},
        }
    )
    return result


def verify(path):
    with ZipFile(path) as archive:
        if sum(x.file_size for x in archive.infolist()) > 50_000_000:
            raise ValueError("Archive too large")
        p = Package.model_validate_json(archive.read("research-package.v1.json"))
        expected = files(p)
        if (
            p.audience != "handoff"
            or sorted(archive.namelist()) != sorted(expected)
            or any(archive.read(k) != v for k, v in expected.items())
        ):
            raise ValueError("Archive mismatch")
        return {
            "verified": True,
            "package_id": p.package_id,
            "synthetic": p.synthetic,
            "quality_status": p.quality_status,
        }


def export(package, path):
    if package.audience != "handoff":
        raise ValueError("Private package")
    content = files(package)
    check_private(content["research-package.v1.json"])
    buf = BytesIO()
    with ZipFile(buf, "w", compression=ZIP_DEFLATED) as archive:
        for name, value in content.items():
            archive.writestr(name, value)
    buf.seek(0)
    result = verify(buf)
    with path.open("xb") as out:
        out.write(buf.getvalue())
    return result


def check_private(payload):
    if re.search(
        rb"(?i)([\w.+-]+@[\w.-]+\.[a-z]{2,}|bearer\s+\S+|(?:api[_-]?key|token|password)\s*[:=]|https?://[^/\s]+@|\b(?:sk|tvly|fc)-[\w-]{10,})",
        payload,
    ):
        raise ValueError("Potential private information")
