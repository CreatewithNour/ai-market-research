"""Private, read-only creative research index over active observations."""

from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import Decimal

from .exchange import notes, scope, source_rows
from .store import normalize

BRANDS = {
    "selection_basis": "Owner reports profitable ads. Individual results require verification.",
    "research_leads": {
        "True Nutra Plus": ["educational hooks", "problem and solution"],
        "Resilia": ["emotional storytelling", "product integration"],
        "RYZE Superfoods": ["lifestyle", "user-generated content", "desire messaging"],
    },
}
TIERS = ("unverified", "strong_signal", "confirmed_winner")
FILTERS = {
    "hook": {"hook", "visual_hook", "verbal_hook", "text_hook"},
    "format": {"format", "content_format"},
    "story": {"story_structure"},
}


def benchmark(values):
    if not values:
        return None
    currency, cpa, spend, purchases = values
    limits = Decimal(cpa), Decimal(spend), int(purchases)
    if not (
        currency.isascii()
        and currency.isalpha()
        and currency.isupper()
        and len(currency) == 3
        and all(x > 0 for x in limits)
        and all(x.is_finite() for x in limits[:2])
    ):
        raise ValueError("Invalid benchmark")
    return currency, *limits


def classify(rows, records, limits, synthetic):
    if any(n.conflicts or n.verification == "disputed" for n in rows):
        return "unverified"
    supported = [
        n
        for n in rows
        if n.verification == "checked"
        and n.reliability == "supported"
        and n.relevance == "direct"
        and n.basis in {"observed", "confirmed"}
    ]
    metrics = [n for n in rows if n.topic.startswith("first_party_")]
    if metrics:
        if (
            synthetic
            or not limits
            or len(metrics) != 2
            or any(n not in supported or n.basis != "confirmed" for n in metrics)
        ):
            return "unverified"
        by_topic = {n.topic: n for n in metrics}
        if len(by_topic) != 2:
            return "unverified"
        spend = by_topic["first_party_spend"]
        purchases = by_topic["first_party_purchases"]
        record = records[spend.evidence_id][0]
        currency, max_cpa, min_spend, min_orders = limits
        if (
            spend.public_reference in record.text.split()
            and record.source == "first_party_ads"
            and record.relation == "exact"
            and spend.evidence_id == purchases.evidence_id
            and spend.period == purchases.period
            and spend.observed_on == purchases.observed_on
            and spend.currency == currency
            and spend.value >= min_spend
            and purchases.value >= min_orders
            and spend.value <= max_cpa * purchases.value
        ):
            return "confirmed_winner"
        return "unverified"
    if any(n.topic == "performance_signal" for n in supported):
        return "strong_signal"
    return "unverified"


def library(c, run, req, args):
    if not 0 <= args.max_age_days <= 36500:
        raise ValueError("Invalid age")
    limits = benchmark(args.benchmark)
    today = datetime.now(UTC).date()
    records = source_rows(c, run, req)
    history = notes(c, run)
    obsolete = {n.replaces for n in history.values()}
    groups = defaultdict(dict)
    gaps = Counter()
    for oid, n in history.items():
        if oid in obsolete or n.domain not in {"advertising", "social"}:
            continue
        if args.brand and normalize(args.brand) != normalize(n.entity):
            continue
        record = records[n.evidence_id][0]
        if record.category != {"advertising": "ad", "social": "social"}[n.domain]:
            gaps["wrong source category"] += 1
        elif not n.platform or not n.public_reference:
            gaps["missing platform or reference"] += 1
        elif (
            n.observed_market != req.market
            or record.language.lower() != req.language.lower()
        ):
            gaps["outside scope"] += 1
        elif not n.observed_on or (today - n.observed_on).days > args.max_age_days:
            gaps["missing date or refresh required"] += 1
        else:
            groups[
                n.domain, normalize(n.entity), normalize(n.platform), n.public_reference
            ][oid] = n

    results = []
    concepts = Counter()
    for (domain, _, _, ref), group in groups.items():
        rows = list(group.values())
        tier = classify(rows, records, limits, req.synthetic)
        if args.tier and args.tier != tier:
            continue
        if any(
            query
            and not any(
                n.topic in topics and normalize(query) in normalize(n.summary)
                for n in rows
            )
            for field, topics in FILTERS.items()
            if (query := getattr(args, field))
        ):
            continue
        concepts.update(
            {
                normalize(n.summary)
                for n in rows
                if n.topic == "concept"
                and n.verification == "checked"
                and not n.conflicts
                and n.basis in {"observed", "confirmed"}
            }
        )
        results.append(
            {
                "brand": rows[0].entity,
                "domain": domain,
                "platform": rows[0].platform,
                "reference": ref,
                "tier": tier,
                "observations": [
                    {
                        "observation_id": oid,
                        "source": records[n.evidence_id][0].source,
                        "relation": records[n.evidence_id][0].relation,
                        **n.model_dump(
                            mode="json",
                            exclude={
                                "span",
                                "entity",
                                "domain",
                                "platform",
                                "public_reference",
                            },
                        ),
                    }
                    for oid, n in group.items()
                ],
            }
        )
    return {
        "schema_version": "creative-library.v1",
        "run": run,
        **scope(req).model_dump(),
        "usage": "Private review only. CPA benchmark results do not establish profit.",
        "as_of": today.isoformat(),
        "max_age_days": args.max_age_days,
        "benchmark": args.benchmark,
        "excluded_observations": dict(gaps),
        "concept_reference_counts": dict(concepts),
        "creatives": results,
    }
