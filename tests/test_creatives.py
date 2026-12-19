from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from market_research.contracts import Batch, Observation
from market_research.creatives import BRANDS, benchmark, classify, library
from market_research.exchange import annotate, answer, template
from market_research.models import Record, Request
from market_research.store import digest, ingest, open_db, start

today = datetime.now(UTC).date()


def observation(eid, topic, span, **extra):
    return Observation(
        domain="advertising",
        topic=topic,
        entity="Example",
        platform="Meta",
        public_reference="ad7",
        evidence_id=eid,
        span=span,
        summary=span,
        observed_market="US",
        observed_on=today,
        verified_on=today,
        verification="checked",
        reliability="supported",
        relevance="direct",
        basis="confirmed",
        origin="export",
        rationale="Reviewed against original",
        **extra,
    )


def test_reference_leads_and_private_index(tmp_path):
    assert set(BRANDS["research_leads"]) == {
        "True Nutra Plus",
        "Resilia",
        "RYZE Superfoods",
    }
    db = open_db(tmp_path, True)
    req = Request(
        project="example",
        max_records=10,
        product="bag",
        market="US",
        language="en",
        synthetic=True,
    )
    run = start(db, req)
    record = Record(
        source="library",
        locator="private://hidden",
        text="A spill opens the demonstration. Multiple variants.",
        category="ad",
        language="en",
        synthetic=True,
        relation="direct",
        rights="redistributable",
    )
    ingest(db, run, req, [record])
    eid = digest([req.project, record.model_dump(mode="json")])
    hook = observation(eid, "visual_hook", "A spill")
    concept = observation(eid, "concept", "demonstration")
    signal = observation(eid, "performance_signal", "Multiple variants")
    args = SimpleNamespace(
        brand="example",
        hook="SPILL",
        format=None,
        story=None,
        tier=None,
        benchmark=None,
        max_age_days=30,
    )

    def add(*items):
        return annotate(
            db,
            run,
            req,
            Batch(
                schema_version="observations.v1",
                synthetic=True,
                observations=list(items),
            ),
        )["added"]

    def index():
        with db.connect() as c:
            return library(c, run, req, args)

    add(hook, concept)
    assert index()["creatives"][0]["tier"] == "unverified"
    oid = add(signal)[0]
    result = index()
    assert result["creatives"][0]["tier"] == "strong_signal"
    assert result["concept_reference_counts"] == {"demonstration": 1}
    assert "private://" not in str(result)
    with db.connect() as c:
        response = answer(c, run, req, template(req, "advertising", 30, "creative"))
        assert any(
            a.question.topic == "visual_hook" and a.observations[0].evidence_id == eid
            for a in response.answers
        )
    add(
        signal.model_copy(
            update={"replaces": oid, "observed_on": today - timedelta(days=35)}
        )
    )
    assert index()["creatives"][0]["tier"] == "unverified"
    args.hook = "missing"
    assert not index()["creatives"]


def test_confirmed_requires_matched_first_party_results():
    eid = "a" * 64
    record = Record(
        source="first_party_ads",
        locator="private://report",
        text="ad7 USD 200 for 10 purchases",
        category="ad",
        relation="exact",
        language="en",
        synthetic=False,
    )
    spend = observation(
        eid,
        "first_party_spend",
        "USD 200",
        value=200,
        unit="spend",
        currency="USD",
        period="May",
    )
    orders = observation(
        eid,
        "first_party_purchases",
        "10 purchases",
        value=10,
        unit="purchases",
        period="May",
    )
    limits = benchmark(["USD", "20", "200", "10"])

    def tier(rows, synthetic=False):
        return classify(rows, {eid: (record, None)}, limits, synthetic)

    assert tier([orders, spend]) == "confirmed_winner"
    assert tier([orders, spend], True) == "unverified"
    assert tier([spend]) == "unverified"
    for change in (
        {"period": "June"},
        {"value": 9},
        {"conflicts": ["b" * 64]},
        {"basis": "reported"},
    ):
        assert tier([spend, orders.model_copy(update=change)]) == "unverified"
    record.source = "public"
    assert tier([spend, orders]) == "unverified"
    with pytest.raises(ValueError):
        benchmark(["USD", "20", "0", "10"])
