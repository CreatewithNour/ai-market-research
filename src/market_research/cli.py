import argparse
import json
import os
import sys
from pathlib import Path

from .customers import build_bank
from .imports import read
from .models import Request, Settings
from .replay import readiness, replay
from .reporting import compile_report, export, markdown, verify
from .skills import NAMES, worklist
from .store import ingest, open_db, sql, start

TERMS = {
    "en": [
        "reviews",
        "problems",
        "alternatives",
        "price",
        "specifications",
        "returns",
        "complaints",
        "comparison",
        "advertising",
        "how to use",
        "questions",
        "limitations",
    ],
    "es": [
        "reseñas",
        "problemas",
        "alternativas",
        "precio",
        "especificaciones",
        "devoluciones",
        "quejas",
        "comparación",
        "publicidad",
        "cómo usar",
        "preguntas",
        "limitaciones",
    ],
    "fr": [
        "avis",
        "problèmes",
        "alternatives",
        "prix",
        "caractéristiques",
        "retours",
        "plaintes",
        "comparatif",
        "publicité",
        "utilisation",
        "questions",
        "limites",
    ],
}


def plan(req):
    terms = TERMS.get(req.language.split("-")[0].lower(), [])
    n = {"quick": 3, "standard": 8, "deep": 12, "custom": 12}[req.profile]
    queries = (
        [
            f"{req.product} {term} {req.market}"
            for term in dict.fromkeys(terms[:n] + req.keywords)
        ]
        if req.product
        else []
    )
    return {
        "queries": queries,
        "language": req.language,
        "identity_review": True,
        "local_terms_needed": not terms,
        "collection": "authorized imports only",
        "estimated_external_usd": 0,
    }


def execute(args):
    if args.command == "verify":
        return verify(args.archive)
    if args.command == "providers":
        return readiness()
    settings = Settings()
    data = Path(".research")
    if args.command == "init":
        req = Request.model_validate_json(args.file.read_bytes())
        req.profile = req.profile or settings.research_profile
        req.max_records = req.max_records or {
            "quick": 300,
            "standard": 3000,
            "deep": 10000,
        }.get(req.profile)
        req = Request.model_validate(req.model_dump())
        engine = open_db(data, req.synthetic)
        return {
            "run": start(engine, req),
            "synthetic": req.synthetic,
            "plan": plan(req),
        }
    engine = open_db(data, args.synthetic)
    run = args.run
    if args.command == "replay":
        return replay(engine, run, args.file, settings)
    with engine.connect() as c:
        req = Request.model_validate_json(
            sql(c, "SELECT request FROM runs WHERE id=?", run).scalar_one()
        )
        if args.command in ("validate", "report", "export"):
            package = compile_report(
                c, run, req, args.analysis, args.coding, args.command == "export"
            )
            if args.command == "export":
                return export(package, args.archive)
            if args.command == "report":
                return (
                    markdown(package)
                    if args.markdown
                    else package.model_dump(mode="json")
                )
            return package.model_dump(
                mode="json",
                include={
                    "quality_status",
                    "coverage",
                    "gaps",
                    "limitations",
                    "contradictions",
                    "costs",
                    "synthetic",
                },
            )
        if args.command == "customers":
            return build_bank(c, run, req, args.coding)
        if args.command == "skill":
            return worklist(c, run, req, args.name, plan(req), args.check)
        if args.command == "plan":
            return plan(req)
        if args.command == "status":
            return {
                "run": run,
                "synthetic": req.synthetic,
                "counts": dict(
                    sql(
                        c,
                        "SELECT kind,count(*) FROM observations WHERE run=? GROUP BY kind",
                        run,
                    ).all()
                ),
                "jobs": [
                    dict(r)
                    for r in sql(
                        c, "SELECT id,cursor,total FROM jobs WHERE run=?", run
                    ).mappings()
                ],
                "analysis": "pending",
            }
        if args.command == "costs":
            return dict(
                sql(
                    c,
                    "SELECT count(*) requests,coalesce(sum(actual),0) spent_micro_usd,coalesce(sum(case when actual is null then estimate end),0) held_micro_usd FROM ledger WHERE run=?",
                    run,
                )
                .mappings()
                .one()
            )
        if args.command == "evidence":
            return [
                {"id": i, "kind": k, "related": l, "record": json.loads(b)}
                for i, k, l, b in sql(
                    c,
                    "SELECT id,kind,related,body FROM evidence JOIN observations ON evidence=id WHERE run=?",
                    run,
                )
            ]
    if args.command == "update":
        return {"run": start(engine, req, run), "parent": run}
    if not args.authorized:
        raise PermissionError("Authorization required")
    config = json.loads(args.mapping.read_text()) if args.mapping else {}
    records = list(
        read(args.file, config.get("defaults", {}), config.get("fields", {}))
    )
    if args.command == "resume":
        from .store import digest

        job = digest([run, [r.model_dump(mode="json") for r in records]])
        with engine.connect() as c:
            sql(c, "SELECT id FROM jobs WHERE id=?", job).scalar_one()
    return {"job": ingest(engine, run, req, records), "records_processed": len(records)}


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description="Offline research workspace")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("providers")
    commands.add_parser("verify").add_argument("archive", type=Path)
    for action in ("validate", "report", "export"):
        sub = commands.add_parser(action)
        sub.add_argument("run")
        sub.add_argument("--synthetic", action="store_true")
        sub.add_argument("--analysis", action="append", default=[], type=Path)
        sub.add_argument("--coding", type=Path)
        if action == "report":
            sub.add_argument("--markdown", action="store_true")
        if action == "export":
            sub.add_argument("archive", type=Path)
    bank = commands.add_parser(
        "customers", help="Compile private customer language and reviewed insights"
    )
    bank.add_argument("run")
    bank.add_argument("--synthetic", action="store_true")
    bank.add_argument("--coding", type=Path)
    skill = commands.add_parser(
        "skill", help="Prepare a private evidence worklist or check analyst citations"
    )
    skill.add_argument("run")
    skill.add_argument("name", choices=NAMES)
    skill.add_argument("--synthetic", action="store_true")
    skill.add_argument("--check", type=Path)
    mock = commands.add_parser(
        "replay", help="Replay simulated pages into a synthetic run"
    )
    mock.add_argument("run")
    mock.add_argument("file", type=Path)
    mock.add_argument("--synthetic", action="store_true", required=True)
    commands.add_parser("init").add_argument("file", type=Path)
    for name in ["plan", "import", "resume", "status", "update", "costs", "evidence"]:
        sub = commands.add_parser(name)
        sub.add_argument("run")
        sub.add_argument("--synthetic", action="store_true")
        if name in ("import", "resume"):
            sub.add_argument("file", type=Path)
            sub.add_argument("--mapping", type=Path)
            sub.add_argument("--authorized", action="store_true", required=True)
    try:
        args = parser.parse_args()
        result = execute(args)
        print(
            result
            if isinstance(result, str)
            else json.dumps(result, ensure_ascii=False, indent=2)
        )
        if args.command == "validate" and result["quality_status"] == "blocked":
            sys.exit(2)
    except Exception as exc:  # noqa: BLE001 - prevent private data leaking via library errors
        print(
            f"{type(exc).__name__}. Check input schema, run ID, dataset, permissions and limits.",
            file=sys.stderr,
        )
        sys.exit(1)
