"""Simulated collection only. All fixture formats are local contracts."""

import os
from typing import Literal

from dotenv import dotenv_values
from pydantic import Field, SecretStr, model_validator

from .models import Contract, Name, Record, Request
from .providers import Limits, collect
from .store import digest, ingest, sql

KEYS = {
    "tavily": "TAVILY_API_KEY",
    "firecrawl": "FIRECRAWL_API_KEY",
    "apify": "APIFY_API_TOKEN",
    "rainforest": "RAINFOREST_API_KEY",
}


def readiness():
    env = dotenv_values(".env", interpolate=False)
    results = {}
    for provider, key in KEYS.items():
        token = SecretStr((os.environ.get(key, env.get(key)) or "").strip())
        results[provider] = {
            "variable": key,
            "configured": bool(token.get_secret_value()),
            "live_enabled": False,
        }
    return results


class Page(Contract):
    status: Literal["ok", "unauthorized", "rate_limited", "unavailable", "timeout"] = (
        "ok"
    )
    response: dict = Field(default_factory=dict)


class Source(Contract):
    provider: Literal["tavily", "firecrawl", "apify", "rainforest"]
    pages: list[Page] = Field(min_length=1, max_length=10)


class Task(Contract):
    purpose: Literal["discovery", "page", "reviews"]
    query: Name
    sources: list[Source] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def check_sources(self):
        compatible = {
            "discovery": {"tavily", "apify"},
            "page": {"firecrawl", "apify"},
            "reviews": {"rainforest", "apify"},
        }
        names = [s.provider for s in self.sources]
        if len(set(names)) != len(names) or not set(names) <= compatible[self.purpose]:
            raise ValueError("Invalid fallback chain")
        return self


class Scenario(Contract):
    synthetic: Literal[True]
    tasks: list[Task] = Field(min_length=1, max_length=20)


class FixtureAdapter:
    def __init__(self, source, page, task, language):
        self.name = "mock-" + source.provider
        self.page = page
        self.task = task
        self.language = language

    def estimate(self, query):
        return 0

    def collect(self, query):
        body = self.page.response
        if self.page.status != "ok":
            raise SimulatedFailure(self.page.status)
        if self.name == "mock-tavily":
            rows = body["results"]
            text_key = "content"
        elif self.name == "mock-firecrawl":
            if body["success"] is not True:
                raise SimulatedFailure("unavailable")
            data = body["data"]
            rows = [{"url": data["metadata"]["sourceURL"], "text": data["markdown"]}]
            text_key = "text"
        elif self.name == "mock-apify":
            rows = body["items"]
            text_key = "text"
        else:
            rows = body["reviews"]
            text_key = "body"
        if not isinstance(rows, list) or len(rows) > 100:
            raise ValueError("Invalid fixture page")
        records = []
        for item in rows:
            records.append(
                Record(
                    text=item[text_key],
                    locator=item["url"],
                    source=self.name,
                    category={
                        "discovery": "search",
                        "page": "web",
                        "reviews": "review",
                    }[self.task.purpose],
                    language=item.get("language", self.language),
                    synthetic=True,
                )
            )
        return records, 0


class SimulatedFailure(Exception):
    """Only explicit fixture failures permit advancing to another source."""


def replay(engine, run, path, settings):
    if not path.is_file() or path.stat().st_size > 2_000_000:
        raise ValueError("Invalid scenario")
    scenario = Scenario.model_validate_json(path.read_bytes())
    with engine.connect() as c:
        req = Request.model_validate_json(
            sql(c, "SELECT request FROM runs WHERE id=?", run).scalar_one()
        )
    if not req.synthetic:
        raise PermissionError("Requires synthetic run")
    limits = Limits(requests=1000, interval_seconds=0)
    outcomes = []
    for task in scenario.tasks:
        attempts = []
        job = None
        for source in task.sources:
            records = []
            status = "empty"
            for index, page in enumerate(source.pages):
                adapter = FixtureAdapter(source, page, task, req.language)
                key = digest([task.purpose, task.query, index, page.model_dump()])
                try:
                    records.extend(
                        collect(
                            engine, run, adapter, key, limits, settings, {adapter.name}
                        )
                    )
                except SimulatedFailure as error:
                    status = str(error)
                    break
            else:
                if records:
                    job = ingest(engine, run, req, records)
                    status = "stored"
            attempts.append(
                {"source": source.provider, "status": status, "pages": index + 1}
            )
            if job:
                break
        outcomes.append({"purpose": task.purpose, "attempts": attempts, "job": job})
    return {
        "synthetic": True,
        "external_requests": 0,
        "tasks": outcomes,
        "gaps": sum(not r["job"] for r in outcomes),
    }
