"""Generate fictional observations for an end-to-end targeted request."""

import json
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from market_research.contracts import Batch, Discovery, Target
from market_research.exchange import annotate, answer, changes, scope
from market_research.models import Record
from market_research.store import digest, ingest, open_db, start

# domain, topic, entity, source, category, literal evidence, optional measurement
FIXTURES = [
    (
        "market",
        "candidate",
        "Fold A",
        "catalog",
        "other",
        "Fold A is a convertible garment bag.",
        {},
    ),
    (
        "market",
        "candidate",
        "Board B",
        "catalog",
        "other",
        "Board B is a packing board.",
        {},
    ),
    (
        "product",
        "mechanism",
        "Fold A",
        "manufacturer",
        "product",
        "The panel folds around a suit.",
        {},
    ),
    (
        "competitor",
        "offer",
        "Board B",
        "store",
        "competitor",
        "A packing guide comes with the board.",
        {},
    ),
    (
        "commercial",
        "supplier_price",
        "Fold A",
        "supplier-a",
        "other",
        "Quote USD 28 per unit.",
        {"value": 28, "unit": "piece", "currency": "USD"},
    ),
    (
        "commercial",
        "supplier_price",
        "Fold A",
        "supplier-b",
        "other",
        "Wholesale offer USD 32 per piece.",
        {"value": 32, "unit": "piece", "currency": "USD"},
    ),
    (
        "seo",
        "search_volume",
        "garment bag",
        "keyword-report",
        "search",
        "Reported 120 searches in the sample month.",
        {
            "value": 120,
            "unit": "searches",
            "period": "sample month",
            "platform": "demo-search",
        },
    ),
    (
        "social",
        "views",
        "packing clip",
        "creator",
        "social",
        "The clip had 400 views in the first week.",
        {
            "value": 400,
            "unit": "views",
            "period": "first week",
            "platform": "demo-social",
        },
    ),
    (
        "advertising",
        "visual_observation",
        "Board B",
        "ad-archive",
        "ad",
        "The panel opens on a suitcase.",
        {},
    ),
    (
        "customer",
        "belief",
        "Fold A",
        "survey",
        "survey",
        "I thought the folded panel might crease my suit.",
        {},
    ),
    (
        "customer",
        "willingness_to_pay",
        "Fold A",
        "interview",
        "interview",
        "I would consider USD 50 for easy packing.",
        {"value": 50, "unit": "piece", "currency": "USD"},
    ),
]


def demo(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    req = Discovery.model_validate_json(
        Path(__file__).with_name("problem.json").read_bytes()
    )
    db = open_db(folder / "db", True)
    run = start(db, req)
    today = datetime.now(UTC).date()
    rows = []
    notes = []
    questions = {}
    for i, (domain, topic, entity, source, category, text, measurement) in enumerate(
        FIXTURES
    ):
        old = topic == "views"
        day = today - timedelta(days=60 if old else 0)
        record = Record(
            text=text,
            source=source,
            category=category,
            language="en",
            locator=f"demo-{i}",
            rights="redistributable",
            synthetic=True,
        )
        rows.append(record)
        notes.append(
            {
                "domain": domain,
                "topic": topic,
                "entity": entity,
                "evidence_id": digest([req.project, record.model_dump(mode="json")]),
                "span": text,
                "summary": text,
                "observed_market": "US",
                "observed_on": day,
                "verified_on": today,
                "verification": "checked",
                "reliability": "supported",
                "relevance": "direct",
                "origin": source,
                "basis": "reported",
                "rationale": "Reviewed synthetic row",
                "public_reference": f"demo-{i}",
                **measurement,
            }
        )
        questions[topic] = {
            "domain": domain,
            "topic": topic,
            "question_id": topic,
            "max_age_days": 30,
        }
    ingest(db, run, req, rows)
    batch = Batch(schema_version="observations.v1", synthetic=True, observations=notes)
    ids = annotate(db, run, req, batch)["added"]
    target = Target(
        schema_version="targeted-request.v1",
        request_id="synthetic-demo",
        questions=list(questions.values()),
        **scope(req).model_dump(),
    )
    with db.connect() as c:
        first = answer(c, run, req, target)
    child = start(db, req, run)
    index = next(i for i, n in enumerate(notes) if n["topic"] == "views")
    updated = rows[index].model_copy(
        update={
            "text": "The new clip reached 510 views in its first week.",
            "locator": "demo-update",
        }
    )
    ingest(db, child, req, [updated])
    correction = notes[index] | {
        "value": 510,
        "evidence_id": digest([req.project, updated.model_dump(mode="json")]),
        "replaces": ids[index],
        "summary": updated.text,
        "span": updated.text,
        "observed_on": today,
        "public_reference": "demo-update",
    }
    revision = Batch(
        schema_version="observations.v1", synthetic=True, observations=[correction]
    )
    annotate(db, child, req, revision)
    with db.connect() as c:
        latest = answer(c, child, req, target)
        delta = changes(c, child)
    db.dispose()
    for name, obj in [
        ("request", target),
        ("observations", batch),
        ("before", first),
        ("revision", revision),
        ("after", latest),
    ]:
        (folder / f"{name}.json").write_text(obj.model_dump_json(indent=2))
    (folder / "changes.json").write_text(json.dumps(delta, indent=2))
    return latest


if __name__ == "__main__":
    Path("private").mkdir(mode=0o700, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir="private")) / "exchange"
    print(folder)
    print(demo(folder).refresh_questions)
