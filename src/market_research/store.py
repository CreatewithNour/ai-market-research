import hashlib
import json
import time
import unicodedata
from contextlib import contextmanager
from difflib import SequenceMatcher
from uuid import uuid4

from alembic.migration import MigrationContext
from sqlalchemy import create_engine

SCHEMA = [
    """CREATE TABLE runs(id TEXT PRIMARY KEY, parent TEXT REFERENCES runs, request TEXT NOT NULL, created REAL NOT NULL)""",
    """CREATE TABLE evidence(id TEXT PRIMARY KEY, body TEXT NOT NULL, fingerprint TEXT NOT NULL, collected REAL NOT NULL)""",
    """CREATE TABLE observations(run TEXT REFERENCES runs, evidence TEXT REFERENCES evidence, related TEXT REFERENCES evidence, kind TEXT, PRIMARY KEY(run,evidence))""",
    """CREATE TABLE jobs(id TEXT PRIMARY KEY, run TEXT REFERENCES runs, cursor INTEGER, total INTEGER)""",
    """CREATE TABLE ledger(id TEXT PRIMARY KEY, project TEXT, product TEXT, run TEXT REFERENCES runs, provider TEXT, estimate INTEGER, actual INTEGER, started REAL)""",
    """CREATE TABLE cache(key TEXT PRIMARY KEY, value TEXT, expires REAL)""",
]


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def sql(c, statement, *params):
    return c.exec_driver_sql(statement, params)


@contextmanager
def write(engine):
    with engine.connect() as c:
        sql(c, "PRAGMA foreign_keys=ON")
        sql(c, "BEGIN IMMEDIATE")
        yield c
        c.commit()


def open_db(root, synthetic):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    root.chmod(0o700)
    file = root / ("synthetic.db" if synthetic else "research.db")
    engine = create_engine("sqlite:///" + str(file), connect_args={"timeout": 15})
    with write(engine) as c:
        migration = MigrationContext.configure(c)
        rev = migration.get_current_revision()
        if rev is None:
            for stmt in SCHEMA:
                sql(c, stmt)
            sql(c, "CREATE TABLE alembic_version(version_num VARCHAR(32) PRIMARY KEY)")
            sql(c, "INSERT INTO alembic_version VALUES ('0001')")
        elif rev != "0001":
            raise ValueError("Unknown schema")
        sql(
            c,
            """CREATE TABLE IF NOT EXISTS research_notes(
        run TEXT REFERENCES runs, id TEXT, body TEXT NOT NULL, PRIMARY KEY(run,id))""",
        )
    return engine


def start(engine, request, parent=None):
    run = uuid4().hex
    with write(engine) as c:
        sql(
            c,
            "INSERT INTO runs VALUES (?,?,?,?)",
            run,
            parent,
            request.model_dump_json(),
            time.time(),
        )
        if parent:
            original = sql(
                c, "SELECT request FROM runs WHERE id=?", parent
            ).scalar_one()
            if json.loads(original) != request.model_dump(mode="json"):
                raise ValueError("Update scope changed")
            sql(
                c,
                "INSERT INTO research_notes SELECT ?,id,body FROM research_notes WHERE run=?",
                run,
                parent,
            )
            sql(
                c,
                "INSERT INTO observations SELECT ?,evidence,related,kind FROM observations WHERE run=?",
                run,
                parent,
            )
    return run


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def ingest(engine, run, request, records, batch=100):
    rows = [r.model_dump(mode="json") for r in records]
    if not rows or any(r["synthetic"] != request.synthetic for r in rows):
        raise ValueError("Empty or mixed dataset")
    if batch < 1:
        raise ValueError("Invalid batch size")
    job = digest([run, rows])
    with write(engine) as c:
        existing = {
            r[0] for r in sql(c, "SELECT evidence FROM observations WHERE run=?", run)
        }
        incoming = {digest([request.project, row]) for row in rows}
        if len(existing | incoming) > request.max_records:
            raise ValueError("Run cap reached")
        sql(c, "INSERT OR IGNORE INTO jobs VALUES (?,?,0,?)", job, run, len(rows))
    while True:
        with write(engine) as c:
            offset = sql(c, "SELECT cursor FROM jobs WHERE id=?", job).scalar_one()
            if offset == len(rows):
                return job
            count = sql(
                c, "SELECT count(*) FROM observations WHERE run=?", run
            ).scalar_one()
            for row in rows[offset : offset + batch]:
                eid = digest([request.project, row])
                if sql(
                    c, "SELECT 1 FROM observations WHERE run=? AND evidence=?", run, eid
                ).first():
                    continue
                if count >= request.max_records:
                    raise ValueError("Run cap reached")
                text = normalize(row["text"])
                fp = digest(text)
                sql(
                    c,
                    "INSERT OR IGNORE INTO evidence VALUES (?,?,?,?)",
                    eid,
                    json.dumps(row),
                    fp,
                    time.time(),
                )
                link = sql(
                    c,
                    "SELECT id FROM evidence JOIN observations ON evidence=id WHERE run=? AND fingerprint=? LIMIT 1",
                    run,
                    fp,
                ).scalar()
                kind = "duplicate" if link else "original"
                if not link and 20 <= len(text) <= 2000:
                    candidates = sql(
                        c,
                        "SELECT id,body FROM evidence JOIN observations ON evidence=id WHERE run=? AND kind=? ORDER BY collected DESC LIMIT 100",
                        run,
                        "original",
                    )
                    for other, body in candidates:
                        prior = normalize(json.loads(body)["text"])
                        if (
                            len(prior) <= 2000
                            and SequenceMatcher(None, text, prior).ratio() >= 0.92
                        ):
                            kind, link = "review", other
                            break
                sql(
                    c, "INSERT INTO observations VALUES (?,?,?,?)", run, eid, link, kind
                )
                count += 1
            sql(
                c,
                "UPDATE jobs SET cursor=? WHERE id=?",
                min(offset + batch, len(rows)),
                job,
            )
