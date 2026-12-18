"""Private, reproducible customer views. No generated customer quotations."""

import re
from collections import defaultdict
from typing import Literal

from pydantic import Field

from .consistency import check_support
from .models import Contract, Name
from .skills import VOC, worklist
from .store import digest, normalize


class Code(Contract):
    field: Literal[
        "situation",
        "segment",
        "problem",
        "pain",
        "frustration",
        "desire",
        "fear",
        "objection",
        "emotion",
        "motivation",
        "trigger",
        "alternative",
        "failed_solution",
        "transformation",
        "current_emotion",
        "desired_emotion",
        "desired_situation",
        "expected_contribution",
        "proof_needed",
        "mass_desire_hypothesis",
        "awareness",
        "criterion",
        "functional_job",
        "emotional_job",
        "social_job",
        "push",
        "pull",
        "anxiety",
        "habit",
        "barrier",
        "contradiction",
        "minority_risk",
        "question",
        "recommendation",
    ]
    span: str = Field(min_length=1, max_length=500, pattern=r"\S")
    theme: Name
    confidence: Literal["low", "medium"] = "low"
    rationale: Name
    opportunity: Name | None = None
    intense: bool = False
    consequence: bool = False
    purchase_link: bool = False


class Review(Contract):
    evidence_id: Name
    origin: Name
    source_family: Name
    market_match: bool
    quality: Literal["limited", "supported"]
    justification: Name
    codes: list[Code] = Field(min_length=1)


class Coding(Contract):
    run: Name
    synthetic: bool
    reviews: list[Review]
    batch_size: int = Field(default=25, ge=2)
    stable_batches: int = Field(default=3, ge=2)
    max_new: int = Field(default=1, ge=0)


def saturation(rows, coding):
    """Analyze independent origins in collection order within one stratum."""
    origins = defaultdict(list)
    for review in rows:
        # A returning contributor's new evidence belongs at the latest observation.
        key = normalize(review.origin)
        previous = origins.pop(key, [])
        previous.append(review)
        origins[key] = previous
    groups = list(origins.values())
    seen = set()
    history = []
    stable = 0
    families = set()
    for pos in range(0, len(groups), coding.batch_size):
        batch = groups[pos : pos + coding.batch_size]
        reviews = [r for group in batch for r in group]
        families.update(
            normalize(r.source_family)
            for r in reviews
            if r.market_match and r.quality == "supported"
        )
        themes = {(n.field, normalize(n.theme)) for r in reviews for n in r.codes}
        new = themes - seen
        seen.update(new)
        critical = any(
            k in {"pain", "desire", "objection", "contradiction", "minority_risk"}
            for k, _ in new
        )
        supported = all(r.quality == "supported" and r.market_match for r in reviews)
        quiet = (
            pos > 0
            and len(batch) == coding.batch_size
            and len(new) <= coding.max_new
            and not critical
            and supported
        )
        stable = stable + 1 if quiet else 0
        history.append(
            {
                "origins": len(batch),
                "new_themes": sorted(new),
                "quality_and_market_checked": supported,
                "stable": bool(quiet),
                "marginal_cost": None,
            }
        )
    return {
        "batches": history,
        "source_families": len(families),
        "stable_batches": stable,
        "candidate": stable >= coding.stable_batches and len(families) >= 2,
    }


def language_index(entries):
    terms = defaultdict(set)
    for row in entries:
        tokens = re.findall(r"[^\W_]+(?:['’][^\W_]+)*", row["text"], re.UNICODE)
        for size in (1, 2, 3):
            for i in range(len(tokens) - size + 1):
                terms[normalize(" ".join(tokens[i : i + size]))].add(row["evidence_id"])
    return [
        {"term": term, "records": len(ids), "evidence_ids": sorted(ids)}
        for term, ids in sorted(terms.items(), key=lambda x: (-len(x[1]), x[0]))[:100]
    ]


def priorities(groups):
    out = []
    for (field, theme), items in groups.items():
        ids = sorted({r.evidence_id for r, n, row in items})
        origins = {normalize(r.origin) for r, n, row in items}
        families = {normalize(r.source_family) for r, n, row in items}
        factors = {
            "market_match": all(r.market_match for r, n, row in items),
            "supported": all(r.quality == "supported" for r, n, row in items),
            "purchase_link": any(n.purchase_link for r, n, row in items),
            "consequence": any(n.consequence for r, n, row in items),
            "intense": any(n.intense for r, n, row in items),
            "families": len(families),
            "origins": len(origins),
            "latest_publication": max(
                (row["published"] or "" for r, n, row in items), default=""
            )
            or None,
        }
        out.append(
            {"field": field, "theme": theme, "evidence_ids": ids, "factors": factors}
        )
    return sorted(
        out,
        key=lambda item: tuple(
            v or 0 if k != "latest_publication" else v or ""
            for k, v in item["factors"].items()
        ),
        reverse=True,
    )


def build_bank(c, run, req, path=None):
    packet = worklist(c, run, req, VOC, {})
    coding = (
        Coding.model_validate_json(path.read_bytes())
        if path
        else Coding(run=run, synthetic=req.synthetic, reviews=[])
    )
    if (coding.run, coding.synthetic) != (run, req.synthetic):
        raise ValueError("Wrong scope")
    reviews = {r.evidence_id: r for r in coding.reviews}
    if len(reviews) != len(coding.reviews):
        raise ValueError("Duplicate coding")
    bank = []
    interpretations = []
    applications = []
    strata = defaultdict(list)
    product_id = digest([req.project, req.product or str(req.url), req.variant])
    for entry in packet["evidence"]:
        eid = entry["id"]
        record = entry["record"]
        voc_id = digest([product_id, eid])
        row = {
            **record,
            "voc_id": voc_id,
            "evidence_id": eid,
            "product_id": product_id,
            "collected_unix": entry["collected_unix"],
            "testimonial_authorized": False,
        }
        bank.append(row)
        strata[(record["relation"], record["language"].lower())].append(row)
        if eid not in reviews:
            continue
        review = reviews[eid]
        seen_codes = set()
        for note in review.codes:
            if note.span not in record["text"]:
                raise ValueError("Invalid source span")
            check_support(note.span, note.theme, note.field, "interpretation")
            if note.opportunity:
                check_support(note.span, note.opportunity, note.field, "hypothesis")
            code_id = digest([voc_id, note.field, note.span, note.theme])
            if code_id in seen_codes:
                raise ValueError("Duplicate code")
            seen_codes.add(code_id)
            interpretations.append(
                {
                    "id": code_id,
                    "voc_id": voc_id,
                    "evidence_id": eid,
                    **note.model_dump(exclude={"opportunity"}),
                    **review.model_dump(exclude={"codes", "evidence_id"}),
                }
            )
            if note.opportunity:
                applications.append(
                    {"interpretation_id": code_id, "hypothesis": note.opportunity}
                )
    if reviews.keys() - {r["evidence_id"] for r in bank}:
        raise ValueError("Ineligible citation")
    reports = []
    for (relation, language), entries in sorted(strata.items()):
        groups = defaultdict(list)
        reviewed = []
        libraries = defaultdict(list)
        for row in entries:
            eid = row["evidence_id"]
            if "?" in row["text"] or "？" in row["text"]:
                libraries["question_candidates"].append(eid)
            if eid not in reviews:
                continue
            r = reviews[eid]
            reviewed.append(r)
            for note in r.codes:
                groups[note.field, normalize(note.theme)].append((r, note, row))
                libraries[note.field].append({"evidence_id": eid, "span": note.span})
        monitor = saturation(reviewed, coding)
        if (
            len(reviewed) != len(entries)
            or relation == "unknown"
            or any(x["reason"] == "review" for x in packet["excluded"])
        ):
            monitor["candidate"] = False
        if any(
            n.field in {"contradiction", "minority_risk"}
            for r in reviewed
            for n in r.codes
        ):
            monitor["candidate"] = False
        monitor["decision"] = (
            "review diminishing returns"
            if monitor.pop("candidate")
            else "continue or review gaps"
        )
        reports.append(
            {
                "relation": relation,
                "language": language,
                "records": len(entries),
                "reviewed": len(reviewed),
                "vocabulary": language_index(entries),
                "libraries": dict(libraries),
                "priorities": priorities(groups),
                "saturation": monitor,
            }
        )
    total = len(bank) + len(packet["excluded"])
    duplicates = sum(x["reason"] == "duplicate" for x in packet["excluded"])
    return {
        "run": run,
        "synthetic": req.synthetic,
        "target_market": req.market,
        "bank": bank,
        "interpretations": interpretations,
        "applications": applications,
        "strata": reports,
        "excluded": packet["excluded"],
        "duplicate_fraction": duplicates / total if total else None,
        "gaps": packet["gaps"],
        "unreviewed": len(bank) - len(reviews),
    }
