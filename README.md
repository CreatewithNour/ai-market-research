# AI market research • offline core

Run `research brands` for the reference list and follow the [Creative Researcher guide](CREATIVES.md) to search authorized ads and organic posts.

For the current offline upgrade see [targeted requests and change tracking](EXCHANGE.md), [domain research methods](FIELDWORK.md) and [ownership audit](OWNERSHIP-AUDIT.md). Run `python examples/exchange/demo.py` to simulate a problem-first request and a single-question refresh.

Start with the [multi-source garment bag demonstration and readiness review](READINESS.md).


Use Python 3.12 and uv from this directory. No subscriptions, credentials or background services are needed.

```bash
export UV_CACHE_DIR=/tmp/research-cache
uv sync --locked
source .venv/bin/activate
pytest -q
research init examples/request.json
```

Copy the returned run ID into RUN. This fictional garment bag example contains three source records including one repeated statement and one competitor observation.

```bash
RUN=replace_with_run_id
research plan "$RUN" --synthetic
research import "$RUN" examples/reviews.csv --synthetic --authorized
research status "$RUN" --synthetic
research costs "$RUN" --synthetic
research evidence "$RUN" --synthetic
research update "$RUN" --synthetic
```

Expect two originals, one duplicate, zero provider requests and pending analysis. Update creates a new run inheriting the observations. To continue an interrupted job use resume in place of import with identical arguments and unchanged data. Each committed batch of 100 persists. Replaying a completed file is safe.

## Authorized inputs

See [request](schemas/request.v1.json) and [record](schemas/record.v1.json) contracts. Store private inputs under ignored private/ and use a trusted working directory. Supply synthetic=false for real requests and records and omit --synthetic on subsequent commands. This flag selects a separate SQLite file under .research/. Only import material you have permission to process and retain. Redact personal data first. The evidence command prints raw records. The databases are local and unencrypted. No automated deletion, redistribution checks or external publishing yet.

Choose automatic, assisted or advanced mode and supply optional context as strings or lists of strings. URL-only requests wait for product identification. No URL is fetched. Query templates support English, Spanish and French. Add localized keywords for other languages. Quick, standard and deep default to 300, 3000 and 10000 observations per run. Custom requires max_records.

CSV and single-sheet XLSX use headers. JSON accepts one object or a list. Plain text, Markdown and saved HTML yield one record per file. Supply missing metadata and optionally map export columns using --mapping private/map.json. Example for a support export with message and ticket columns follows.

```json
{
  "defaults": {"source":"support","category":"support","language":"en","synthetic":false,"relation":"unknown"},
  "fields": {"message":"text","ticket":"locator"}
}
```

Fields select and rename columns. For plain documents omit fields and supply locator in defaults. Use unique source locators. Maximum input size is 5 MB and XLSX expanded size is capped at 20 MB. Formulas are rejected. Product relationship and category are supplied by the importer. Duplicate refers to normalized statement text within a run. Near matches against up to 100 recent originals are flagged for review only. Counts cannot establish independent customer prevalence.

## Controls

.env.example lists defaults. Paid operations default to disabled with zero budget. The internal adapter interface requires an allowlist, bounded estimates and explicit limits. Costs use millionths of USD. Request counts and provider limits apply across the selected database. Cache entries are run-specific. Unresolved charges remain reserved. No live adapters are connected. See [manifest](IMPLEMENTATION.md) for scope and [provider register](PROVIDERS.md) for verification gaps.

## Phase 3 • offline provider replay

Use the synthetic RUN from the quick start. No keys are needed.

```bash
research providers
research replay "$RUN" examples/providers.json --synthetic
research status "$RUN" --synthetic
research costs "$RUN" --synthetic
```

The example simulates discovery, extraction and review collection. Five local attempts produce four records. The costs command counts simulated attempts in the synthetic database. External requests and spending remain zero. Successful pages are cached for one hour. Repeating the scenario retries the simulated failure and reuses cached successes. Changed page content produces a new cache key.

Scenario files describe local test data only. Each task gives a purpose, query and ordered sources. A source supplies 1–10 pages, each with a response or a simulated failure status. An empty result, timeout, authorization failure, rate limit or unavailable source advances to the next listed compatible fixture. No data from an incomplete page sequence enters evidence. Exhausted tasks appear as gaps. Invalid input and budget errors stop processing. No URLs are fetched. Do not put keys or real records in scenarios.

See [provider setup and activation requirements](PROVIDERS.md#offline-replay-and-future-setup).

## Phase 4 • research skills

From the repository root with the virtual environment active, initialize a new synthetic run as above and use its ID as RUN.

```bash
research import "$RUN" examples/skills.csv --authorized --synthetic
research skill "$RUN" research-director --synthetic
research skill "$RUN" customer-review-research --synthetic
research skill --help
```

The director maps available evidence to the seven specialist skills and lists gaps. Specialist commands return private original records, product relationships, excluded duplicate IDs and tentative text matches. They do not perform semantic analysis. Keep this output local. See [the shared analyst protocol](RESEARCH-METHODS.md) for annotation examples and limitations.

Use the corresponding SKILL.md and method.md under [.agents/skills](.agents/skills) with Codex or a human analyst. If automatic discovery is unavailable, explicitly reference the relevant file. After preparing a private assessment, use the same command with --check private/assessment.json. This verifies eligible IDs and exact source spans, carries forward usage rights and product relationships, and prints checked annotations. It does not save the file or validate the truth of an interpretation.

The available names are research-director, product-intelligence, competitor-intelligence, customer-review-research, community-research, social-media-research, advertising-intelligence and search-intelligence. The example contains fictional data including a competitor zipper complaint. The complaint must never be reported as a target product defect.

## Phase 5 • customer intelligence

See [the customer workflow](CUSTOMERS.md) for the private Voice of Customer bank, analyst coding, Jobs-to-be-Done, descriptive factors and saturation checks. The two additional skill names are voice-of-customer and consumer-insight.

## Phase 6 • validation and reporting

See [reporting and handoff](REPORTING.md) for private validation, 45-section Markdown and JSON briefs and local ZIP verification. With the environment activated, run `bash examples/report-demo.sh` for a fictional example. The two final skills are research-validation and research-brief.
