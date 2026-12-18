import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from market_research.models import Record, Request
from market_research.reporting import Package, compile_report, export, markdown, verify
from market_research.store import digest, ingest, open_db, start


@pytest.fixture
def sample(tmp_path):
    db = open_db(tmp_path, True)
    req = Request(
        project="demo",
        product="bag",
        market="US",
        language="en",
        synthetic=True,
        max_records=10,
    )
    run = start(db, req)
    records = [
        Record(
            text=text,
            source=source,
            locator="private-locator",
            synthetic=True,
            category="product",
            relation="exact",
            language="en",
            rights=rights,
        )
        for text, source, rights in [
            ("width 22 cm", "source-A", "redistributable"),
            ("claims 18 cm", "source-B", "redistributable"),
            ("secret internal statement", "private-brand", "internal"),
        ]
    ]
    ingest(db, run, req, records)
    notes = [
        {
            "evidence_id": digest([req.project, r.model_dump(mode="json")]),
            "field": "specification",
            "assessment": r.text,
            "span": r.text,
            "classification": "observation",
            "confidence": "low",
            "rationale": "unverified listing",
        }
        for r in records
    ]

    def make(handoff=False):
        path = tmp_path / "analysis.json"
        path.write_text(
            json.dumps(
                {
                    "skill": "product-intelligence",
                    "run": run,
                    "synthetic": True,
                    "annotations": notes,
                    "gaps": ["confidential gap"],
                }
            )
        )
        with db.connect() as c:
            return compile_report(c, run, req, [path], handoff=handoff)

    return make, notes


def test_brief_and_release(sample, tmp_path):
    make, notes = sample
    notes[1]["classification"] = "contradiction"
    private = make()
    assert len(private.sections) == markdown(private).count("## ") == 45
    assert private.quality_status == "limited"
    assert len(private.evidence) == 3
    with pytest.raises(ValueError):
        export(private, tmp_path / "private.zip")
    package = make(True)
    assert len(package.evidence) == 2
    assert len(next(iter(package.contradictions.values()))) == 1
    dest = tmp_path / "demo.zip"
    export(package, dest)
    assert verify(dest)["synthetic"]
    with ZipFile(dest) as z:
        content = b"".join(z.read(n) for n in z.namelist())
        assert all(
            term not in content
            for term in (
                b"secret internal",
                b"private-locator",
                b"private-brand",
                b"confidential gap",
            )
        )
    with pytest.raises(FileExistsError):
        export(package, dest)
    with ZipFile(dest, "a") as z:
        z.writestr("extra.txt", "bad")
    with pytest.raises(ValueError):
        verify(dest)


def test_restricted_contradiction(sample):
    make, notes = sample
    notes[-1]["classification"] = "contradiction"
    with pytest.raises(ValueError):
        make(True)


def test_blocked(sample):
    make, notes = sample
    notes.clear()
    assert make().quality_status == "blocked"
    with pytest.raises(ValueError):
        make(True)


def test_unsupported(sample):
    make, notes = sample
    notes[0]["span"] = "incorrect"
    with pytest.raises(ValueError):
        make()


def test_sensitive(sample, tmp_path):
    make, notes = sample
    notes[0]["assessment"] = "private@example.invalid"
    with pytest.raises(ValueError):
        export(make(True), tmp_path / "bad.zip")


def test_contract(sample):
    make, _ = sample
    assert Package.model_json_schema() == json.loads(
        Path("schemas/research-package.v1.json").read_text()
    )
    data = make(True).model_dump()
    data["evidence"].clear()
    with pytest.raises(ValueError):
        Package.model_validate(data)


@pytest.mark.parametrize(
    "field",
    [
        "opportunity",
        "creative style",
        "persona",
        "marketing-angle",
        "awareness",
        "sophistication",
    ],
)
def test_no_strategic_handoff(sample, field):
    make, notes = sample
    notes[0].update(field=field, assessment="STRATEGIC_CANARY")
    package = make(True)
    assert "STRATEGIC_CANARY" not in package.model_dump_json()
    assert any("withheld" in gap for gap in package.gaps)
