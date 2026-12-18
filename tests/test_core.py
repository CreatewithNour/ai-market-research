import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from openpyxl import Workbook

from market_research import store
from market_research.cli import plan
from market_research.imports import read
from market_research.models import Record, Request, Settings
from market_research.providers import Limits, collect

request_data = json.loads(Path("examples/request.json").read_text())
records = list(read(Path("examples/reviews.csv"), {}, {}))


@pytest.fixture
def workspace(tmp_path):
    db = store.open_db(tmp_path, True)
    req = Request(**request_data, profile="standard", max_records=20)
    return db, store.start(db, req), req


def test_inputs(workspace):
    _, _, req = workspace
    assert len(plan(req)["queries"]) == 8
    assert "precio" in " ".join(
        plan(req.model_copy(update={"language": "es"}))["queries"]
    )
    for patch in [
        {"product": None},
        {"profile": "custom"},
        {"url": "file:///abc"},
        {"url": "https://user:pass@example.org"},
    ]:
        with pytest.raises(ValueError):
            Request.model_validate(request_data | patch)


def test_replay_and_version(workspace):
    db, run, req = workspace
    for _ in range(2):
        store.ingest(db, run, req, records)
    new = store.start(db, req, run)
    with db.connect() as c:
        assert store.sql(c, "SELECT count(*) FROM evidence").scalar() == 3
        assert (
            store.sql(
                c,
                "SELECT count(*) FROM observations WHERE run=? AND kind='duplicate'",
                new,
            ).scalar()
            == 1
        )
        assert (
            store.sql(c, "SELECT count(*) FROM observations WHERE run=?", run).scalar()
            == 3
        )
    with pytest.raises(ValueError):
        store.ingest(db, run, req, [records[0].model_copy(update={"synthetic": False})])


def test_resume(workspace, monkeypatch):
    db, run, req = workspace
    original = store.normalize

    def interrupt(text):
        if text.startswith("Ejemplo"):
            raise InterruptedError
        return original(text)

    with monkeypatch.context() as m:
        m.setattr(store, "normalize", interrupt)
        with pytest.raises(InterruptedError):
            store.ingest(db, run, req, records, batch=1)
    with db.connect() as c:
        assert store.sql(c, "SELECT cursor FROM jobs").scalar() == 2
    store.ingest(db, run, req, records)
    with db.connect() as c:
        assert store.sql(c, "SELECT cursor FROM jobs").scalar() == 3


def test_near_duplicate(workspace):
    db, run, req = workspace
    store.ingest(
        db,
        run,
        req,
        [records[0], records[0].model_copy(update={"text": records[0].text + "!"})],
    )
    with db.connect() as c:
        assert store.sql(
            c, "SELECT related FROM observations WHERE kind='review'"
        ).scalar()


@pytest.mark.parametrize("ext", ["txt", "md", "html", "json", "xlsx", "csv"])
def test_import_types(tmp_path, ext):
    path = tmp_path / f"data.{ext}"
    defaults = records[0].model_dump(exclude={"text"})
    mapping = {}
    if ext == "xlsx":
        book = Workbook()
        book.active.append(["text"])
        book.active.append(["sample"])
        book.save(path)
    elif ext == "csv":
        mapping = {"body": "text"}
        path.write_text("body,ignored\nsample,private")
    else:
        path.write_text(
            {
                "json": '[{"text":"sample"}]',
                "html": "<script>bad()</script><p>sample</p>",
            }.get(ext, "sample")
        )
    assert next(iter(read(path, defaults, mapping))).text == "sample"


class Fake:
    name = "fixture"
    calls = 0
    price = 5

    def estimate(self, query):
        return self.price

    def collect(self, query):
        self.calls += 1
        if query == "timeout":
            raise TimeoutError
        return records, 5


policy = Limits(
    project=20, product=20, run=5, provider=20, requests=4, interval_seconds=0
)
settings = Settings(enable_paid_requests=True, research_budget_usd=1)


def test_race(workspace):
    db, run, _ = workspace
    fake = Fake()

    def attempt(q):
        try:
            return collect(db, run, fake, q, policy, settings, {"fixture"})
        except PermissionError:
            return None

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(attempt, "abcd"))
    assert results.count(None) == 3 and fake.calls == 1


def test_cache_and_rate(workspace):
    db, run, _ = workspace
    fake = Fake()
    limits = policy.model_copy(update={"run": 20, "interval_seconds": 60})
    for _ in range(2):
        assert collect(db, run, fake, "a", limits, settings, {"fixture"}) == records
    with pytest.raises(PermissionError):
        collect(db, run, fake, "b", limits, settings, {"fixture"})
    assert fake.calls == 1


def test_unknown_disabled_and_unresolved(workspace):
    db, run, _ = workspace
    fake = Fake()
    with pytest.raises(PermissionError):
        collect(db, run, fake, "a", policy, settings)
    with pytest.raises(PermissionError):
        collect(
            db,
            run,
            fake,
            "a",
            policy,
            Settings(enable_paid_requests=False),
            {"fixture"},
        )
    fake.price = None
    with pytest.raises(PermissionError):
        collect(db, run, fake, "a", policy, settings, {"fixture"})
    fake.price = 5
    with pytest.raises(TimeoutError):
        collect(db, run, fake, "timeout", policy, settings, {"fixture"})
    with pytest.raises(PermissionError):
        collect(db, run, fake, "b", policy, settings, {"fixture"})
    assert fake.calls == 1


@pytest.mark.parametrize("scope", ["project", "product", "run", "provider", "requests"])
def test_limits(workspace, scope):
    db, run, _ = workspace
    with pytest.raises(PermissionError):
        collect(
            db,
            run,
            Fake(),
            "a",
            policy.model_copy(update={scope: 0}),
            settings,
            {"fixture"},
        )


def test_contract_files():
    for model in (Request, Record):
        assert (
            json.loads(Path(f"schemas/{model.__name__.lower()}.v1.json").read_text())
            == model.model_json_schema()
        )


def test_cli(tmp_path):
    import subprocess
    import sys

    binary = Path(sys.executable).parent / "research"

    def invoke(*args):
        return json.loads(subprocess.check_output([binary, *args], cwd=tmp_path))

    run = invoke("init", Path("examples/request.json").resolve())["run"]
    path = Path("examples/reviews.csv").resolve()
    for action in ["import", "resume", "import"]:
        invoke(action, run, path, "--authorized", "--synthetic")
    assert invoke("status", run, "--synthetic")["counts"] == {
        "original": 2,
        "duplicate": 1,
    }
    assert invoke("costs", run, "--synthetic")["requests"] == 0
    assert invoke("update", run, "--synthetic")["parent"] == run
    assert len(invoke("evidence", run, "--synthetic")) == 3
    assert (
        subprocess.run(
            [binary, "status", run], cwd=tmp_path, capture_output=True, check=False
        ).returncode
        == 1
    )


def test_record_limit(workspace):
    db, run, req = workspace
    with pytest.raises(ValueError):
        store.ingest(
            db, run, req.model_copy(update={"max_records": 2}), records, batch=1
        )
    with db.connect() as c:
        assert store.sql(c, "SELECT count(*) FROM jobs").scalar() == 0
