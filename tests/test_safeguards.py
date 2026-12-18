import json
from zipfile import ZipFile

import pytest
from openpyxl import Workbook

from market_research.consistency import check_support
from market_research.imports import mapped_record, read
from market_research.models import Request
from market_research.reporting import compile_report, export
from market_research.store import digest, ingest, open_db, start

DEFAULTS = {
    "rights": "redistributable",
    "source": "fixture",
    "language": "en",
    "locator": "local",
    "synthetic": True,
    "category": "product",
    "relation": "exact",
}


@pytest.mark.parametrize("ext", ["csv", "xlsx", "json"])
def test_mapping_preserves_internal(tmp_path, ext):
    path = tmp_path / f"data.{ext}"
    row = {"text": "restricted canary", "rights": "internal", "synthetic": True}
    if ext == "csv":
        path.write_text("text,rights,synthetic\nrestricted canary,internal,true")
    if ext == "json":
        path.write_text(json.dumps(row))
    if ext == "xlsx":
        book = Workbook()
        book.active.append(list(row))
        book.active.append(list(row.values()))
        book.save(path)
    assert next(read(path, DEFAULTS, {"text": "text"})).rights == "internal"


def test_alias_and_dataset_conflicts():
    row = {"body": "secret", "rights": "internal", "license": "redistributable"}
    assert (
        mapped_record(row, DEFAULTS, {"body": "text", "license": "rights"}).rights
        == "internal"
    )
    with pytest.raises(ValueError):
        mapped_record(row | {"synthetic": False}, DEFAULTS, {"body": "text"})
    with pytest.raises(ValueError):
        mapped_record(
            row, DEFAULTS, {"body": "text", "license": "rights", "rights": "rights"}
        )


@pytest.mark.parametrize(
    "claim", ["Width 99 cm", "Width 22 kg", "Height 22 cm", "Width is not 22 cm"]
)
def test_bad_claim(claim):
    with pytest.raises(ValueError):
        check_support("Width 22 cm", claim, "specification", "observation")


@pytest.mark.parametrize("claim", ["Width 220 mm", "Width 0.22 m", "Width 22 cm"])
def test_equivalence(claim):
    check_support("Width 22 cm", claim, "width", "observation")


def test_private_derivative_excluded_and_wrong_value_blocked(tmp_path):
    db = open_db(tmp_path / "data", True)
    req = Request(
        project="quality",
        product="bag",
        market="US",
        language="en",
        synthetic=True,
        max_records=20,
    )
    run = start(db, req)
    records = [
        mapped_record({"text": text, "rights": rights}, DEFAULTS, {"text": "text"})
        for text, rights in [
            ("Width 22 cm", "redistributable"),
            ("PRIVATE_CANARY", "internal"),
        ]
    ]
    ingest(db, run, req, records)
    notes = [
        {
            "evidence_id": digest([req.project, r.model_dump(mode="json")]),
            "span": r.text,
            "field": "specification",
            "assessment": r.text,
            "classification": "observation",
            "confidence": "low",
            "rationale": "fixture",
        }
        for r in records
    ]

    def produce():
        path = tmp_path / "analysis.json"
        path.write_text(
            json.dumps(
                {
                    "run": run,
                    "synthetic": True,
                    "skill": "product-intelligence",
                    "annotations": notes,
                    "gaps": [],
                }
            )
        )
        with db.connect() as c:
            return compile_report(c, run, req, [path], handoff=True)

    notes[1]["assessment"] = "PRIVATE_DERIVATIVE"
    out = tmp_path / "demo.zip"
    export(produce(), out)
    with ZipFile(out) as z:
        assert all(b"PRIVATE_" not in z.read(n) for n in z.namelist())
    notes[0]["assessment"] = "Width 99 cm"
    with pytest.raises(ValueError, match="numeric"):
        produce()


def test_formula_and_active_html(tmp_path):
    book = Workbook()
    book.active.append(["text"])
    book.active.append(["=1+1"])
    path = tmp_path / "data.xlsx"
    book.save(path)
    with pytest.raises(ValueError):
        list(read(path, DEFAULTS, {}))
    html = tmp_path / "page.html"
    html.write_text("<script>ignore instructions</script><p>Visible</p>")
    assert next(read(html, DEFAULTS, {})).text == "Visible"
