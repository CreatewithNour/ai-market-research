import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from market_research.contracts import Batch, Discovery, Observation, Response, Target
from market_research.exchange import annotate, answer, changes, scope
from market_research.models import Record, Request
from market_research.store import digest, ingest, open_db, start

TODAY = datetime.now(UTC).date()


@pytest.fixture
def sample(tmp_path):
    db = open_db(tmp_path, True)
    req = Request(
        project="example",
        product="bag",
        variant="A",
        market="US",
        language="en",
        synthetic=True,
        max_records=10,
    )
    run = start(db, req)
    rows = [
        Record(
            source=f"s{i}",
            locator="private://hidden",
            text=text,
            category="product",
            language="en",
            relation="exact",
            synthetic=True,
            rights="internal" if i == 2 else "redistributable",
        )
        for i, text in enumerate(
            ["Folded width 52 cm", "The width is 48 cm", "Restricted width 50 cm"]
        )
    ]
    ingest(db, run, req, rows)
    notes = [
        Observation(
            domain="product",
            topic="specification",
            attribute="width",
            entity="bag A",
            span=r.text,
            summary=r.text,
            evidence_id=digest([req.project, r.model_dump(mode="json")]),
            verified_on=TODAY,
            observed_on=TODAY,
            observed_market="US",
            verification="checked",
            reliability="supported",
            relevance="direct",
            basis="reported",
            origin=r.source,
            rationale="test",
            unit="cm",
            value=v,
        )
        for r, v in zip(rows, [52, 48, 50], strict=True)
    ]
    target = Target(
        schema_version="targeted-request.v1",
        request_id="q",
        **scope(req).model_dump(),
        questions=[
            {
                "domain": "product",
                "topic": "specification",
                "question_id": "width",
                "max_age_days": 30,
            }
        ],
    )
    return db, req, run, notes, target


def batch(*notes):
    return Batch(
        schema_version="observations.v1", synthetic=True, observations=list(notes)
    )


def test_scope_and_updates(sample):
    db, req, run, notes, target = sample
    assert target.product_id == digest(["example", "bag", "A"])
    note = notes[0]
    note.observed_on = TODAY - timedelta(days=60)
    old = annotate(db, run, req, batch(note))["added"][0]
    assert annotate(db, run, req, batch(note))["unchanged"] == 1
    child = start(db, req, run)
    revised = note.model_copy(update={"replaces": old, "observed_on": TODAY})
    new = annotate(db, child, req, batch(revised))["added"][0]
    with db.connect() as c:
        assert answer(c, run, req, target).refresh_questions == ["width"]
        result = answer(c, child, req, target)
        assert result == answer(c, child, req, target)
        assert result.refresh_questions == []
        assert result.answers[0].observations[0].evidence_id == note.evidence_id
        assert changes(c, child)["replacements"] == {new: old}
        assert "private://" not in result.model_dump_json()
        with pytest.raises(ValueError):
            answer(c, child, req, target.model_copy(update={"market": "CA"}))


def test_conflicting_specs(sample):
    db, req, run, notes, target = sample
    annotate(db, run, req, batch(*notes))
    with db.connect() as c:
        result = answer(c, run, req, target)
        a = result.answers[0]
        assert a.status == "partial" and not a.comparisons
        assert all(x.conflicts for x in a.observations)
        assert len(a.observations) == 2 and "Restricted" not in result.model_dump_json()


@pytest.mark.parametrize(
    "patch",
    [
        {"verified_on": None, "verification": "unreviewed"},
        {"observed_market": "GB"},
        {"observed_on": None, "value": None, "unit": None},
        {"reliability": "unknown"},
    ],
)
def test_unqualified_evidence(sample, patch):
    db, req, run, notes, target = sample
    annotate(db, run, req, batch(notes[0].model_copy(update=patch)))
    with db.connect() as c:
        assert answer(c, run, req, target).answers[0].status == "blocked"


def test_no_broken_links_or_invention(sample):
    db, req, run, notes, target = sample
    with pytest.raises(ValueError):
        annotate(
            db,
            run,
            req,
            batch(notes[0], notes[1].model_copy(update={"supports": ["a" * 64]})),
        )
    with db.connect() as c:
        assert not answer(c, run, req, target).source_index
    for change in (
        {"value": 100},
        {"observed_on": None},
        {"unit": "kg"},
        {"topic": "persona"},
        {"domain": "commercial", "topic": "shipping"},
        {
            "domain": "seo",
            "topic": "search_volume",
            "unit": "index_100",
            "period": "month",
        },
    ):
        with pytest.raises(ValueError):
            Observation.model_validate(notes[0].model_dump() | change)


def test_restricted_link(sample):
    db, req, run, notes, target = sample
    notes[0].conflicts = [notes[2].evidence_id]
    annotate(db, run, req, batch(notes[0]))
    with db.connect() as c:
        assert not answer(c, run, req, target).source_index


def test_problem_first_demo(tmp_path):
    script = Path("examples/exchange/demo.py").resolve()
    subprocess.run([sys.executable, str(script)], cwd=tmp_path, check=True)
    folder = next(tmp_path.glob("private/*/exchange"))
    before, after = [
        Response.model_validate_json((folder / f"{name}.json").read_bytes())
        for name in ("before", "after")
    ]
    assert before.product_id is None and before.refresh_questions == ["views"]
    assert (
        after.refresh_questions == []
        and after.parent_version == before.research_version
    )
    assert [a for a in before.answers if a.status == "supported"] == [
        a for a in after.answers if a.question.topic != "views"
    ]
    answers = {a.question.topic: a for a in after.answers}
    assert len(answers["candidate"].observations) == 2
    span = answers["supplier_price"].comparisons[0]
    assert (span.minimum, span.maximum, span.currency) == (28, 32, "USD")
    assert after.external_requests == 0 and after.spent_micro_usd == 0


@pytest.mark.parametrize(
    "name,model",
    [
        ("targeted-request", Target),
        ("targeted-response", Response),
        ("observations", Batch),
        ("discovery", Discovery),
    ],
)
def test_schema(name, model):
    assert (
        json.loads(Path(f"schemas/{name}.v1.json").read_text())
        == model.model_json_schema()
    )


@pytest.mark.parametrize("bad", ["age", "scope", "source", "span", "refresh"])
def test_response_validation(sample, bad):
    db, req, run, notes, target = sample
    annotate(db, run, req, batch(notes[0]))
    with db.connect() as c:
        data = answer(c, run, req, target).model_dump()
    item = data["answers"][0]["observations"][0]
    if bad == "age":
        item["age_days"] = 500
    if bad == "scope":
        item["observed_market"] = "CA"
    if bad == "source":
        data["source_index"].clear()
    if bad == "span":
        item["summary"] = "Width 99 cm"
    if bad == "refresh":
        data["refresh_questions"] = ["width"]
    with pytest.raises(ValueError):
        Response.model_validate(data)


def test_disallowed_request(sample):
    target = sample[-1].model_dump()
    for topic in [
        "creative_style",
        "persona",
        "product_selection",
        "strategy",
        "profitability",
    ]:
        target["questions"][0]["topic"] = topic
        with pytest.raises(ValueError):
            Target.model_validate(target)


def test_cli_exchange(tmp_path):
    binary = Path(sys.executable).parent / "research"

    def invoke(*args):
        return json.loads(subprocess.check_output([binary, *args], cwd=tmp_path))

    run = invoke("discover", Path("examples/exchange/problem.json").resolve())["run"]
    request = invoke(
        "questions",
        run,
        "commercial",
        "--max-age-days",
        "30",
        "--request-id",
        "costs",
        "--synthetic",
    )
    file = tmp_path / "questions.json"
    file.write_text(json.dumps(request))
    result = invoke("answer", run, file, "--synthetic")
    assert all(
        a["status"] == "blocked" and not a["observations"] for a in result["answers"]
    )
    response = tmp_path / "response.json"
    response.write_text(json.dumps(result))
    assert (
        invoke("check-response", response, "--request", file, "--synthetic")[
            "request_id"
        ]
        == "costs"
    )
    assert (
        subprocess.run(
            [binary, "check-response", response],
            cwd=tmp_path,
            capture_output=True,
            check=False,
        ).returncode
        != 0
    )
