import json
from pathlib import Path

import pytest

from market_research.models import Request, Settings
from market_research.replay import readiness, replay
from market_research.store import open_db, sql, start


@pytest.fixture
def scenario(tmp_path):
    db = open_db(tmp_path, True)
    req = Request.model_validate_json(Path("examples/request.json").read_text())
    run = start(db, req.model_copy(update={"max_records": 50}))
    config = json.loads(Path("examples/providers.json").read_text())

    def execute():
        path = tmp_path / "scenario.json"
        path.write_text(json.dumps(config))
        return replay(db, run, path, Settings(_env_file=None))

    return db, config, execute


def test_full_example(scenario):
    db, _, execute = scenario
    for _ in range(2):
        result = execute()
        assert result["gaps"] == result["external_requests"] == 0
        assert result["tasks"][2]["attempts"] == [
            {"source": "rainforest", "status": "rate_limited", "pages": 1},
            {"source": "apify", "status": "stored", "pages": 2},
        ]
    with db.connect() as c:
        assert sql(c, "SELECT count(*) FROM evidence").scalar() == 4
        assert sql(c, "SELECT count(*) FROM cache").scalar() == 4
        assert sql(c, "SELECT count(*) FROM ledger").scalar() == 6
        assert sql(c, "SELECT sum(estimate) FROM ledger").scalar() == 0
        rows = [json.loads(r[0]) for r in sql(c, "SELECT body FROM evidence")]
        assert all(r["synthetic"] and r["relation"] == "unknown" for r in rows)
        assert any(r["language"] == "es" for r in rows)


@pytest.mark.parametrize(
    "status", ["unauthorized", "timeout", "unavailable", "rate_limited"]
)
def test_partial_pagination(scenario, status):
    db, config, execute = scenario
    config["tasks"][2]["sources"][1]["pages"][1] = {"status": status}
    result = execute()
    assert result["gaps"] == 1
    assert result["tasks"][2]["attempts"][-1]["status"] == status
    with db.connect() as c:
        assert sql(c, "SELECT count(*) FROM evidence").scalar() == 2


def test_primary_success_skips_fallback(scenario):
    db, config, execute = scenario
    config["tasks"][2]["sources"][0]["pages"] = [
        {"response": {"reviews": [{"url": "fixture:1", "body": "synthetic review"}]}}
    ]
    assert len(execute()["tasks"][2]["attempts"]) == 1
    with db.connect() as c:
        assert (
            sql(
                c, "SELECT count(*) FROM ledger WHERE provider=?", "mock-apify"
            ).scalar()
            == 0
        )


def test_empty_fallback(scenario):
    _, config, execute = scenario
    config["tasks"][2]["sources"][0]["pages"] = [{"response": {"reviews": []}}]
    result = execute()
    assert result["tasks"][2]["attempts"][0]["status"] == "empty"
    assert result["gaps"] == 0


def test_bad_chain_rejected(scenario):
    db, config, execute = scenario
    config["tasks"][2]["sources"][0]["provider"] = "tavily"
    with pytest.raises(ValueError):
        execute()
    with db.connect() as c:
        assert sql(c, "SELECT count(*) FROM ledger").scalar() == 0


def test_real_run_rejected(tmp_path):
    db = open_db(tmp_path, False)
    run = start(
        db,
        Request(
            project="private",
            product="sample",
            market="US",
            language="en",
            synthetic=False,
        ),
    )
    with pytest.raises(PermissionError):
        replay(db, run, Path("examples/providers.json"), Settings())
    with db.connect() as c:
        assert sql(c, "SELECT count(*) FROM ledger").scalar() == 0


def test_presence_only(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TAVILY_API_KEY", "test-canary")
    monkeypatch.delenv("FIRECRAWL_API_KEY", raising=False)
    Path(".env").write_text("FIRECRAWL_API_KEY=test-canary")
    flags = readiness()
    assert flags["tavily"]["configured"] and flags["firecrawl"]["configured"]
    assert "test-canary" not in json.dumps(flags)
    assert not any(v["live_enabled"] for v in flags.values())
