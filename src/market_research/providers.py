"""Internal adapter boundary. Monetary values are integer millionths of a USD."""

import json
import time
from typing import Protocol
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, NonNegativeInt

from .models import Record
from .store import digest, sql, write


class Limits(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    project: NonNegativeInt = 0
    product: NonNegativeInt = 0
    run: NonNegativeInt = 0
    provider: NonNegativeInt = 0
    requests: NonNegativeInt = 0
    interval_seconds: NonNegativeInt = 1
    ttl: NonNegativeInt = 3600


class Adapter(Protocol):
    name: str

    def estimate(self, query: str) -> int | None: ...
    def collect(self, query: str) -> tuple[list[Record], int | None]: ...


def collect(
    engine, run, adapter: Adapter, query, limits: Limits, settings, allowed=frozenset()
):
    if adapter.name not in allowed:
        raise PermissionError("Disabled provider")
    key = digest([run, adapter.name, query])
    ticket = uuid4().hex
    with write(engine) as c:
        now = time.time()
        req = json.loads(
            sql(c, "SELECT request FROM runs WHERE id=?", run).scalar_one()
        )
        hit = sql(
            c, "SELECT value FROM cache WHERE key=? AND expires>?", key, now
        ).scalar()
        if hit:
            return [Record.model_validate(r) for r in json.loads(hit)]
        price = adapter.estimate(query)
        if type(price) != int or price < 0:
            raise PermissionError("Unknown cost")
        if price and not settings.enable_paid_requests:
            raise PermissionError("Paid requests disabled")
        total = sql(
            c, "SELECT coalesce(sum(coalesce(actual,estimate)),0) FROM ledger"
        ).scalar_one()
        if total + price > int(settings.research_budget_usd * 1000000):
            raise PermissionError("Global cap")
        scopes = {
            "project": req["project"],
            "product": digest([req["project"], req["product"] or req["url"]]),
            "run": run,
            "provider": adapter.name,
        }
        for column, value in scopes.items():
            used = sql(
                c,
                f"SELECT coalesce(sum(coalesce(actual,estimate)),0) FROM ledger WHERE {column}=?",
                value,
            ).scalar_one()
            if used + price > getattr(limits, column):
                raise PermissionError("Scope cap")
        count, last = sql(
            c, "SELECT count(*),max(started) FROM ledger WHERE provider=?", adapter.name
        ).one()
        if count >= limits.requests or (last and now - last < limits.interval_seconds):
            raise PermissionError("Request or rate limit")
        sql(
            c,
            "INSERT INTO ledger VALUES (?,?,?,?,?,?,NULL,?)",
            ticket,
            *scopes.values(),
            price,
            now,
        )
    # A timeout leaves the full reservation outstanding. Never retry automatically.
    records, actual = adapter.collect(query)
    if type(actual) != int or actual < 0:
        raise ValueError("Unresolved charge")
    with write(engine) as c:
        sql(c, "UPDATE ledger SET actual=? WHERE id=?", actual, ticket)
    if actual > price:
        raise ValueError("Provider exceeded estimate")
    if any(r.synthetic != req["synthetic"] for r in records):
        raise ValueError("Dataset mismatch")
    with write(engine) as c:
        sql(
            c,
            "INSERT OR REPLACE INTO cache VALUES (?,?,?)",
            key,
            json.dumps([r.model_dump(mode="json") for r in records]),
            time.time() + limits.ttl,
        )
    return records
