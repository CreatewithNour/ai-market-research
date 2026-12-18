# Implementation manifest • 2026-12-16

Status at first review. Update after each phase with commands, outcomes, remaining gaps and provider verification dates. [Architecture](PHASE-1.md) and [provider register](PROVIDERS.md) are proposals.

|Phase|Status|Work and exit check|
|---|---|---|
|1 Audit and architecture|Draft delivered, provider verification partial|Empty checkout and Git reads checked. Codex layout and seven provider interfaces checked in source. Pricing, terms, method attribution and downstream acceptance outstanding. Await approval.|
|2 Core|Offline core implemented|Package, configuration, CLI, schemas, migrations, imports, normalization, evidence links, checkpoints, cache and budget ledger. Reimport a multilingual fixture without duplicate counts, resume interrupted runs and reject concurrent overspend.|
|3 Providers|Offline replay verified, live work deferred|Implement common adapter interface and mocks. Verify each register row before real integration. Test pagination, missing credentials, unavailable sources, retries, rate limits, cache and unknown charges. Live checks require separate authorization.|
|4 Research skills|Eight skill definitions and CLI checks implemented|Director and collection skills 02–08, method cards and discovery tests. Check ambiguous identities, wrong variants, unsupported URLs, competitor attribution, empty results and multilingual queries.|
|5 Customer intelligence|Offline bank and analyst workflow implemented|Skills 09–10. Verify quote spans, translation separation, near duplicates, suspicious reviews, minority cases, segment hypotheses and stopping rules.|
|6 Validation and reporting|Offline checks, reports and handoff implemented|Skills 11–12. Test contradictions, unsupported conclusions, corrections, schema failures, archive integrity, missing rights and traceability. Downstream import requires its actual schemas.|
|7 QA and documentation|Pending|Run full unit, integration, orchestration, security and export suites. Demonstrate a convertible garment travel bag from request through planning, product and competitor matching, reviews, community analysis, VoC, insights, validation and package with costs and gaps. Isolate clearly labeled synthetic fixtures. Document install, provider setup, usage and limitations.|

Every test case will record objective, input, expected behavior, pass criteria, failure condition and observed result. Include adversarial content, private URLs, credential leaks and data deletion.

## Phase 2 execution

Approved offline scope implemented. Python package and locked dependencies, request and record schemas, SQLite revision 0001, resumable import jobs, versioned runs, multilingual planning, internal provider protocol, transactional reservations, rate limits and cache. See README for reproducible CLI steps.

Verified uv sync --locked, research --help, ruff check src tests and pytest -q (21 passed). Synthetic CLI smoke test covered import, replay, resume, status, costs, evidence, update and workspace separation. Separate interruption simulation verified saved cursor recovery. Fake adapter only for budgets, concurrency, rate limits and cache. No live integrations or paid traffic.

Limits include manual product identity and category assignment, bounded near-match search, three template languages and a single initial database revision. No live provider orchestration, automated rights review, research agents or final reporting yet. 

## Phase 3 execution

Implemented provider binding presence checks and synthetic replay for Tavily, Firecrawl, Apify and Rainforest. Tests cover multi-page ingestion, compatible fallback, cache reuse, redaction, real-run rejection and incomplete pages. CLI demo returned three successful tasks with four synthetic records, five simulated attempts and USD 0 spent. The full suite passed 31 tests. No real API requests, credentials or purchases.

Live integrations remain deferred. Official pricing pages returned proxy 403. Current terms, endpoint behavior, authorized scopes and pricing must be verified before activation. Credentials alone cannot enable live access. Phase 4 can use manual imports and synthetic records independently.

## Phase 4 execution

Added eight repository skill definitions and method cards, shared analyst instructions, CLI worklists and analysis.v1 citation checks. The full pytest suite passed 40 tests. All eight CLI commands ran against seven fictional garment bag records. Product intelligence excluded the direct competitor complaint. Citation tests rejected wrong scopes, excluded duplicates and altered spans.

The active executor skill catalog returned no entries. Automatic discovery and autonomous agent performance remain unverified. Use the repository instructions directly. Heuristic cues are mostly English and require analyst review. No live collection or external model requests. Phase 5 covers Voice of Customer and Consumer Insight analysis.

## Phase 5 execution

Added skills 09 and 10, customer coding schema, on-demand bank, linked interpretation and opportunity records, vocabulary, field libraries, within-group priority ordering and batch monitoring. Verified the synthetic CLI example with an excluded duplicate and separate competitor language. All 54 pytest cases passed, including translated-span rejection, repeated contributors, diversity, new objections and priority ordering. Ruff checks passed.

Coding requires analyst judgment. Automatic skill discovery remains unverified. Marginal costs are unavailable per batch. The monitor proposes review only. No live API traffic. Next phase is validation, reporting and handoff.

## Phase 6 execution

Skills 11 and 12, validation and gap reports, flagged contradiction links, 45-section briefs, schema and local ZIP export implemented. Full suite passed 62 tests. Ruff checks passed. The fictional CLI demo imported three records, excluded one duplicate and produced a limited archive with one interpretation and one opportunity hypothesis. Archive verification succeeded on disk. No live APIs or external transfer.

Review remains necessary for meaning, consent, sensitive data and omitted counterevidence. Automatic skill discovery and MarketingStrategiest compatibility remain unverified. Phase 7 still needs the complete multi-source demonstration and final security and documentation review.
