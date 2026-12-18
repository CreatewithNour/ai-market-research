"""Offline, scoped answers from reviewed evidence. Never invokes a provider."""

import json
from collections import Counter
from datetime import UTC, datetime

from .contracts import (
    Answer,
    Batch,
    Citation,
    Comparison,
    Discovery,
    Observation,
    Response,
    Scope,
    Target,
)
from .models import Record
from .reporting import check_private
from .store import digest, normalize, sql, write


def scope(req):
    project = digest(req.project)
    if isinstance(req, Discovery):
        subject = digest([req.project, req.kind, req.subject])
        product = None
    else:
        product = subject = digest(
            [req.project, req.product or str(req.url), req.variant]
        )
    return Scope(
        project_id=project,
        product_id=product,
        subject_id=subject,
        market=req.market,
        language=req.language,
        synthetic=req.synthetic,
    )


def source_rows(c, run, req):
    rows = {}
    for eid, body, ts in sql(
        c,
        """SELECT id,body,collected FROM evidence JOIN observations ON evidence=id
        WHERE run=? AND kind='original'""",
        run,
    ):
        record = Record.model_validate_json(body)
        if (
            record.synthetic != req.synthetic
            or digest([req.project, json.loads(body)]) != eid
        ):
            raise ValueError("Evidence integrity")
        rows[eid] = (record, datetime.fromtimestamp(ts, UTC))
    return rows


def notes(c, run):
    result = {}
    for oid, body in sql(
        c, "SELECT id,body FROM research_notes WHERE run=? ORDER BY id", run
    ):
        note = Observation.model_validate_json(body)
        if digest(note.model_dump(mode="json")) != oid:
            raise ValueError("Observation integrity")
        result[oid] = note
    return result


def annotate(engine, run, req, batch: Batch):
    if batch.synthetic != req.synthetic:
        raise ValueError("Dataset mismatch")
    today = datetime.now(UTC).date()
    with write(engine) as c:
        records = source_rows(c, run, req)
        existing = notes(c, run)
        replaced = {n.replaces for n in existing.values() if n.replaces}
        added = []
        for n in batch.observations:
            oid = digest(n.model_dump(mode="json"))
            if oid in existing:
                continue
            if n.evidence_id not in records:
                raise ValueError("Unknown or excluded evidence")
            record, _ = records[n.evidence_id]
            if (
                n.domain == "product"
                and record.relation != "exact"
                and not isinstance(req, Discovery)
            ):
                raise ValueError("Target product requires exact relation")
            if n.domain == "customer" and record.category not in {
                "review",
                "community",
                "support",
                "survey",
                "social",
                "interview",
            }:
                raise ValueError("Missing customer source")
            if n.span not in record.text:
                raise ValueError("Source span mismatch")
            if any(
                d and d > today
                for d in (n.observed_on, n.verified_on, record.published)
            ):
                raise ValueError("Future date")
            if any(e not in records for e in n.supports + n.conflicts):
                raise ValueError("Broken evidence link")
            if n.replaces:
                old = existing.get(n.replaces)
                if (
                    old is None
                    or n.replaces in replaced
                    or (old.domain, old.topic, old.entity, old.attribute)
                    != (n.domain, n.topic, n.entity, n.attribute)
                ):
                    raise ValueError("Invalid replacement")
                replaced.add(n.replaces)
            sql(
                c,
                "INSERT INTO research_notes VALUES(?,?,?)",
                run,
                oid,
                n.model_dump_json(),
            )
            existing[oid] = n
            added.append(oid)
    return {"added": added, "unchanged": len(batch.observations) - len(added)}


def changes(c, run):
    parent = sql(c, "SELECT parent FROM runs WHERE id=?", run).scalar_one()

    def ids(version):
        return {
            r[0]
            for r in sql(c, "SELECT evidence FROM observations WHERE run=?", version)
        }

    before = ids(parent)
    after = ids(run)
    current = notes(c, run)
    return {
        "parent": parent,
        "run": run,
        "added_evidence": sorted(after - before),
        "retained": len(before & after),
        "removed_evidence": sorted(before - after),
        "new_observations": sorted(current.keys() - notes(c, parent).keys()),
        "replacements": {oid: n.replaces for oid, n in current.items() if n.replaces},
    }


def compare(found):
    groups = {}
    for item in found:
        if item.value is None or item.conflicts:
            continue
        key = (
            item.entity,
            item.attribute,
            item.unit,
            item.currency,
            item.platform,
            item.period,
            item.basis,
            item.relation,
        )
        groups.setdefault(key, []).append(item)
    result = []
    for group in groups.values():
        if len({r.evidence_id for r in group}) < 2:
            continue
        first = group[0]
        values = [r.value for r in group]
        result.append(
            Comparison(
                entity=first.entity,
                unit=first.unit,
                currency=first.currency,
                platform=first.platform,
                period=first.period,
                basis=first.basis,
                minimum=min(values),
                maximum=max(values),
                observation_ids=[r.observation_id for r in group],
            )
        )
    return result


def answer(c, run, req, target: Target):
    current = scope(req)
    if any(getattr(target, k) != v for k, v in current.model_dump().items()):
        raise ValueError("Scope mismatch")
    today = datetime.now(UTC).date()
    records = source_rows(c, run, req)
    history = notes(c, run)
    obsolete = {n.replaces for n in history.values()}
    active = {k: n for k, n in history.items() if k not in obsolete}
    answers = []
    for q in target.questions:
        origins = set()
        found = []
        reasons = Counter()
        for oid, n in active.items():
            if q.attribute and n.attribute != q.attribute:
                continue
            if (n.domain, n.topic) != (q.domain, q.topic) or (
                q.entity and q.entity != n.entity
            ):
                continue
            r, collected = records[n.evidence_id]
            if q.relation and r.relation != q.relation:
                continue
            if q.sources and any(
                records[x][0].source not in q.sources
                for x in [n.evidence_id, *n.supports, *n.conflicts]
            ):
                continue
            if r.rights != "redistributable" or any(
                records[x][0].rights != "redistributable"
                for x in n.supports + n.conflicts
            ):
                reasons["withheld by source rights"] += 1
                continue
            if (
                r.language.lower() != req.language.lower()
                or n.observed_market != req.market
            ):
                reasons["market or language mismatch"] += 1
                continue
            if (
                n.verification != "checked"
                or not n.observed_on
                or n.reliability == "unknown"
                or n.relevance == "unknown"
            ):
                reasons["review or date required"] += 1
                continue
            age = (today - n.observed_on).days
            if age > q.max_age_days:
                reasons["refresh required"] += 1
                continue
            if n.conflicts:
                reasons["contrary evidence"] += 1
            if (
                n.basis in {"estimate", "assumption"}
                or n.reliability != "supported"
                or n.relevance != "direct"
            ):
                reasons["limited support"] += 1
            else:
                origins.add(normalize(n.origin))
            info = n.model_dump(
                exclude={"topic", "domain", "origin", "public_reference", "rationale"}
            )
            found.append(
                Citation(
                    **info,
                    observation_id=oid,
                    source=r.source,
                    category=r.category,
                    rights=r.rights,
                    reference=n.public_reference,
                    published=r.published,
                    collected_at=collected,
                    language=r.language,
                    relation=r.relation,
                    age_days=age,
                )
            )
        if q.domain == "product" and q.topic == "specification":
            for item in found:
                others = {
                    o.evidence_id
                    for o in found
                    if o.entity == item.entity
                    and o.attribute == item.attribute
                    and o.unit == item.unit
                    and o.period == item.period
                    and o.value is not None
                    and item.value is not None
                    and o.value != item.value
                    and o.evidence_id != item.evidence_id
                }
                if others:
                    reasons["inconsistent measured specifications"] += 1
                    item.conflicts = sorted(set(item.conflicts) | others)
        if len(origins) < q.min_origins:
            reasons["insufficient distinct supported origins"] += 1
        status = "blocked" if not found else "partial" if reasons else "supported"
        answers.append(
            Answer(
                question=q,
                status=status,
                observations=found,
                comparisons=compare(found),
                gaps=sorted(reasons),
                distinct_origins=len(origins),
            )
        )
    response = Response(
        **current.model_dump(),
        schema_version="targeted-response.v1",
        request_id=target.request_id,
        research_version=run,
        source_index={
            eid: records[eid][0].source
            for a in answers
            for item in a.observations
            for eid in [item.evidence_id, *item.supports, *item.conflicts]
        },
        parent_version=sql(c, "SELECT parent FROM runs WHERE id=?", run).scalar_one(),
        as_of=today,
        answers=answers,
        refresh_questions=[
            a.question.question_id for a in answers if a.status != "supported"
        ],
    )
    check_private(response.model_dump_json().encode())
    return response


def template(req, domain, days, request_id):
    from .contracts import TOPICS

    fields = (
        [(domain, t) for t in TOPICS[domain].split()]
        if domain in TOPICS
        else [
            ("market", "candidate"),
            ("market", "demand"),
            ("customer", "pain"),
            ("customer", "desire"),
            ("market", "competitive_density"),
            ("competitor", "feature"),
            ("product", "feature"),
            ("commercial", "supplier_price"),
            ("commercial", "shipping"),
            ("commercial", "selling_price"),
            ("market", "advertising_signal"),
            ("market", "scalability_signal"),
        ]
    )
    return Target(
        schema_version="targeted-request.v1",
        request_id=request_id,
        **scope(req).model_dump(),
        questions=[
            {
                "question_id": f"{d}.{topic}",
                "domain": d,
                "topic": topic,
                "max_age_days": days,
            }
            for d, topic in fields
        ],
    )


def brief(response):
    """Render a plain-text summary. Data is intentionally never parsed as HTML."""
    lines = [
        "SYNTHETIC DEMO" if response.synthetic else "REVIEW REQUIRED",
        response.usage,
        f"Request {response.request_id} • {response.market} • {response.language} • {response.as_of}",
    ]
    for result in response.answers:
        lines.append(
            f"\n{result.question.question_id} — {result.status} ({result.distinct_origins} supported origins)"
        )
        for row in result.observations:
            lines.append(
                f"  {row.entity} · {row.relation} · {row.basis} · {row.observed_on} · {row.summary} [{row.evidence_id}]"
            )
        for group in result.comparisons:
            lines.append(
                f"  Range for {group.entity} ({group.basis}) {group.minimum}–{group.maximum} {group.currency or ''} / {group.unit}"
            )
        lines.extend(f"  Gap — {gap}" for gap in result.gaps)
    return "\n".join(lines)
