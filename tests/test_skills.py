import json
from pathlib import Path

import pytest

from market_research.cli import plan
from market_research.imports import read
from market_research.models import Request
from market_research.skills import NAMES, RULES, Analysis, worklist
from market_research.store import ingest, open_db, start


@pytest.fixture
def workspace(tmp_path):
    db = open_db(tmp_path, True)
    req = Request.model_validate_json(
        Path("examples/request.json").read_text()
    ).model_copy(update={"profile": "standard", "max_records": 50})
    run = start(db, req)

    def inspect(name, check=None):
        with db.connect() as c:
            return worklist(c, run, req, name, plan(req), check)

    def load():
        for path in ["examples/skills.csv", "examples/reviews.csv"]:
            ingest(db, run, req, list(read(Path(path), {}, {})))

    return inspect, load


@pytest.mark.parametrize("name", NAMES)
def test_skill_contract(workspace, name):
    folder = Path(".agents/skills") / name
    skill = (folder / "SKILL.md").read_text()
    assert skill.startswith(f"---\nname: {name}\ndescription: ")
    assert f"research skill RUN {name}" in skill
    assert "Illustrative acceptance case" in (folder / "method.md").read_text()
    inspect, load = workspace
    assert inspect(name)["status"] == "missing evidence"
    load()
    result = inspect(name)
    assert result["status"] == "awaiting review"
    if name in RULES:
        assert any(e["candidate_cues"] for e in result["evidence"])
    else:
        assert all(result["source_matrix"].values())
        assert result["saturation"] == "unassessed"
        assert result["plan"]["estimated_external_usd"] == 0


def test_scope_and_citations(workspace, tmp_path):
    inspect, load = workspace
    load()
    name = "customer-review-research"
    work = inspect(name)
    assert work["coverage"] == {"review": 3}
    assert len(work["excluded"]) == 1
    item = next(e for e in work["evidence"] if e["record"]["locator"] == "review-B")
    assert item["id"] in [
        e["id"] for e in inspect("competitor-intelligence")["evidence"]
    ]
    assert item["id"] not in [
        e["id"] for e in inspect("product-intelligence")["evidence"]
    ]
    note = {
        "evidence_id": item["id"],
        "span": "zipper jammed",
        "field": "reported failure",
        "assessment": "One reported jam",
        "classification": "experience",
        "confidence": "low",
        "rationale": "Single account",
    }
    report = {
        "run": work["run"],
        "skill": name,
        "annotations": [note],
        "synthetic": True,
        "gaps": [],
    }
    path = tmp_path / "check.json"
    path.write_text(json.dumps(report))
    assert inspect(name, path)["annotations"][0]["relation"] == "direct"
    for patch in [
        {"run": "other"},
        {"synthetic": False},
        {"skill": "research-director"},
        {"annotations": [note | {"span": "not in text"}]},
        {"annotations": [note | {"evidence_id": work["excluded"][0]["id"]}]},
    ]:
        path.write_text(json.dumps(report | patch))
        with pytest.raises(ValueError):
            inspect(name, path)
    assert Analysis.model_json_schema() == json.loads(
        Path("schemas/analysis.v1.json").read_text()
    )
