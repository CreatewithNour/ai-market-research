# AI market research agency • Phase 1 decision document

**Recommendation** Approve an imports-first Python application with 12 Codex skills sharing one evidence store. First prove that a reviewer can trace an exported finding back to an authorized original and that a competitor review cannot become evidence about the target product. Keep all external collection disabled until individually approved.

## Audit and boundaries

The selected CreatewithNour/ai-market-research checkout had only .git, unborn work branch, no remote refs including main, no instructions, lockfiles, dependencies, tests, CI or application. Git read access worked. Python 3.12.14 and SQLite 3.53.1 are available. No connected market data or general search tool was exposed. No matching provider variables appeared in the initial name check. No downstream checkout was supplied. Network access is restricted. See [provider evidence and costs](PROVIDERS.md).

Target Codex. [OpenAI's repository tests](https://github.com/openai/codex/blob/b31c466ef0af7740403a57bc3c67d0f69c0f78cf/codex-rs/core/tests/suite/skills.rs) demonstrate .agents/skills/<slug>/SKILL.md with YAML name and description followed by Markdown instructions. Installed built-ins also use this header. Test actual discovery and routing here after approval. Keep entry points concise, load references, method cards, decision rules, templates, examples and checklists on demand. Point to shared schemas and tests. No separate service per skill.

Research ends at findings and qualified opportunities. MarketingStrategiest owns positioning, offers, copy and strategy. ai-video-creative-skills owns creative production. Neither receives unrestricted access to the database.

## Architecture and input contract

One Python 3.12 package in src/market_research with CLI, orchestration, policy, providers, imports, evidence, analysis, validation and export modules. Proposed dependencies include Pydantic for typed contracts and JSON Schema, SQLAlchemy and Alembic for storage and migrations, HTTPX for adapters, openpyxl for XLSX and pytest for tests. Lock versions and verify installation in Phase 2. Use the existing Codex session for assisted analysis. No separate model API by default. Offline CLI runs deterministic work and reports pending human or agent steps explicitly.

|research-request.v1 field|Proposed rule|
|---|---|
|product|URL or identifying description with an authorized source. Optional name, brand, variant, identifiers. Block product-specific conclusions until identity resolves.|
|market, language|Country or market required. Record BCP 47 language and confirm ambiguous multilingual scope.|
|mode|Automatic discovers attributes and alternatives. Assisted adds supplier, marketplace and competitor links, media, specs, documents and reviews. Advanced adds costs, currency, pricing, offers, performance, support, refunds, objectives and restrictions.|
|profile|Quick for screening, Standard by default for initial research, Deep for broader investigation, Custom for explicit limits. Independent of input mode.|
|policy|Allowed sources, locales, priorities, rights, retention, record and request caps, retries, timeout, cache TTL, saturation parameters and budget. Deny paid calls by default.|
|provenance|Project and product IDs assigned on creation, run ID and parent version on refresh. Separate synthetic and real workspaces.|

No required personas, benefits or angles. Ask only for essential ambiguities. A URL alone with collection disabled produces a plan and a request for authorized material, never invented findings.

### Run sequence

1. Director converts a natural-language request to validated input. Resolve product identity, variants and target market before pooling evidence.
2. Build multilingual query families for identity, use, mechanisms, alternatives, complaints, desired outcomes, failed solutions, comparisons, price, offers, ads and questions. Record query ancestry and negative matches. Use the brief's coverage ranges as editable planning targets, never minimum findings.
3. Forecast cost and check permissions. Prefer authorized imports and valid cached results. Support CSV, JSON, XLSX, TXT, Markdown, saved HTML and mapped exports for reviews, surveys, support, interviews, product and competitor documents and ad performance. Reject unsupported formats explicitly.
4. Adapters return the same source envelope as imports. Validate, normalize, classify, link duplicates and checkpoint batches. Preserve partial progress and record unavailable sources. Fallback only within the original permissions and budget.
5. Skills propose coded observations and interpretations. Recheck citations, identify gaps and contradictions, and collect another authorized batch only when justified.
6. Independent validation determines release status. Generate linked JSON and Markdown, coverage and cost report, and one transferable archive.

Proposed CLI verbs under research are init, plan, import, run, skill, status, costs, resume, update, validate, report and export. Use durable stage states, idempotency keys and source cursors. Resume the same run after interruption. Refresh creates a new version with a change log.

## Skill and method design

Each row names a proposed method and output. Expert names are reading leads from the brief. Attribution and specific procedures require source review before publication. No claim of book access.

|Skill|Method and reading lead|Output and boundary|
|---|---|---|
|01 Director|Sampling and research design, Malhotra and Kotler|Plan, coverage matrix, query sets and stopping decisions. Disclose selection bias.|
|02 Product|Attribute and outcome mapping, Levitt and Kotler|Variant dossier and fact/claim register. Do not infer demonstrated benefits from features.|
|03 Competitor|Substitute analysis and benchmarking, Porter, Kim and Mauborgne|Direct, indirect and alternative comparison with dated currency, shipping and offer terms.|
|04 Reviews|Review mining, Wiebe and Halbert|Code exact, close, direct competitor, indirect competitor, similar and alternative reviews separately. Flag incentives.|
|05 Community|Netnography and past behavior, Kozinets and Fitzpatrick|Thread context, attempts and workarounds. Preserve reply relationships and community norms.|
|06 Social|Contextual thematic analysis, Kozinets and Berger|Comment themes by platform and creator. Engagement cannot establish prevalence.|
|07 Advertising|Structured content analysis, Ogilvy, Hopkins and Schwartz|Observed claims, hooks, mechanisms, proof and offers. Longevity cannot establish profitability.|
|08 Search|Intent and awareness classification, Google documentation and Schwartz|Localized demand signals with time windows. Keep measured volume separate from inferred intent.|
|09 Voice of Customer|Verbatim mining, Wiebe and Collier|Quote bank, vocabulary, questions, emotion and usage guidance. Never synthesize quotations.|
|10 Consumer Insight|Jobs-to-be-Done, switching analysis and buying journeys, Christensen, Moesta and Revella|Situations, pain, desires, fears, objections, triggers, failed solutions, segments and transformations as supported hypotheses.|
|11 Validation|Triangulation and bias review, Malhotra and ICC/ESOMAR|Independent evidence audit, contradiction register, gaps and release decision.|
|12 Brief|Conclusion-first synthesis, Minto|Traceable 45-section brief and handoff. No new unsupported conclusions.|

Each method card will separate sourced expert work, established practice and proposed AI rules. Include citation and verification status, purpose, fit and exclusions, inputs, steps, deliverables, interpretation, checks, mistakes, limitations and complementary methods. For example, use switching analysis when a buyer describes a sequence. Code prior solution, trigger, anxiety and outcome against spans. Leave absent motives unknown. Look for counterexamples and compare interview evidence. A star rating alone cannot reconstruct a journey. Use laddering only with appropriate interview evidence.

## Evidence model

SQLite initially with foreign keys, transactional migrations and a single writer. Keep database access behind repositories and test PostgreSQL migration before multi-worker deployment. Use opaque stable IDs, UTC timestamps, integer monetary units with currency, explicit unknowns and immutable revisions subject to deletion policy.

- projects → products → variants. Runs bind project, product, market, language, research version, input hash, profile and parent run. Stage attempts, queries and checkpoints support recovery.
- sources → source_versions → evidence. Store platform, native ID, canonical URL or private locator, publication and collection dates, original language, content hash, permitted snapshot reference, exact span, product relation, geography, source type, rights and expiry. Join evidence to runs without copying originals.
- evidence_links record duplicates, syndication, translations, corrections and relationships. Exact hashes precede near-match review. Preserve distinct experiences and count each independent origin once.
- claims and findings link many-to-many to evidence with supports, contradicts or qualifies roles. Store scope, classification, confidence rationale, reviewer and version. Keep supplier claims, competitor observations, customer reports, verified facts, interpretations, assumptions and hypotheses distinct.
- voc_spans → codes → themes → insights → opportunity hypotheses. Also store competitors, offers, ad observations, search metrics, quality checks, gaps, contradictions, batch statistics and export history.
- provider_requests, cache_entries, reservations and ledger entries track requests, costs and unresolved outcomes. Key cache by normalized request, permissions, locale and freshness. Never reuse across unauthorized projects.

### Voice of Customer

1. Original layer retains authorized verbatim spans and source context. Validate exact text against the original. Store translation separately with language and provenance. Restrict sensitive originals or omit if retention is prohibited.
2. Interpretation layer links spans to situations, segment and awareness hypotheses, emotions, problems, objections, alternatives, motivations, triggers and desired outcomes. Keep analyst and model versions. Count unique origins and report denominators by language and product relation.
3. Application layer links hypotheses to validated insights with limitations. Export indexed phrase, question, emotion, pain, desire and objection libraries subject to rights. Advertising testimonial permission defaults to absent.

### Proposed stopping rule and release checks

For each product relation, language, market and source stratum, review batches of 25 relevant independent records. After a baseline, flag diminishing returns when three successive batches each yield at most one new theme and no new material pain, desire, objection, contradiction or minority risk. Require two independent source families for a broader assessment. These are configurable pilot thresholds, not statistical guarantees. Log duplicates, quality, diversity, cost per new theme and uncovered groups. High duplication triggers source review. Stop on exhausted permissions, budget, timeout or source availability with the actual reason. Never label those stops saturation.

A second review starts with original evidence. Check authenticity, recency, incentives, geography, language, independence, variant, sample bias, relevance and missing categories. Compare conflicting statements by use case, version, date and market. Keep both sides. High confidence for a recurring qualitative pattern requires multiple independent matching origins across source families with no unresolved material conflict. Single anecdotes stay scoped. A verified specification requires authoritative matching documentation. No population estimates from convenience samples.

Block release for broken citations, leaked private data, rights violations, fabricated quotes, synthetic contamination or unsupported assertions. Allow a clearly limited package for documented gaps. Flag contradicted claims and exclude them from verified facts.

## Security and cost controls

Default RESEARCH_BUDGET_USD=0 and ENABLE_PAID_REQUESTS=false. Check cache first. In one write transaction reserve the worst-case charge against project, product, run and provider limits and request caps. Refuse unknown prices. Reconcile actuals, hold ambiguous charges and prevent blind retries. Require explicit budget increases. See [register](PROVIDERS.md).

Use ignored private storage, restricted file permissions, secure credential bindings, .env.example with names only, redacted logs and explicit export allowlists. Minimize personal data before analysis. Propagate deletions to derived records, cache and future exports and flag prior packages for withdrawal. Treat web and file text as untrusted evidence. Block private, link-local and metadata destinations at resolution and connection including redirects. Limit download and decompression sizes, never execute embedded instructions or spreadsheet formulas, and prohibit sending confidential material externally without permission.

## MarketingStrategiest contract proposal

Publish research-package.v1.json validated by a separate JSON Schema 2020-12 definition. Ship one archive with manifest.json listing relative paths, hashes, schema versions and record counts, research-brief.json and research-brief.md covering all 45 requested topics, and linked product/, market/, competitors/, customers/, voice-of-customer/, evidence/ and validation/ records. Include ad and search observations, evidence relationships, quality, gaps, contradictions, coverage and cost. Mark missing sections with reasons. Omit empty artifacts.

|Required contract group|Fields or invariants|
|---|---|
|Identity|schema_version, package_id, project_id, product_id, research_version, generated_at, target_market, target_language, synthetic flag|
|Research|Typed references to verified facts, claims, competitors, ads, market, search, customer intelligence, segments, pains, desires, objections, motivations, triggers, situations, failed solutions, jobs and VoC|
|Finding|finding_id, classification, scoped statement, evidence_ids, contrary_evidence_ids, confidence, rationale, limitations, usage_restrictions. Unsupported questions belong in gaps.|
|Evidence|evidence_id, source_id, permitted locator, date, product relation, language, rights, confidence and permitted excerpt or redaction reason|
|Assurance|quality_status, limitations, coverage, costs, restrictions, missing categories and version history|

Proposed mapping into brief.json uses package identity, scope, summary and limitations. findings.json consumes typed findings and citation arrays. Preserve evidence IDs or generate a reversible crosswalk. Reject unknown major versions, invalid hashes, dangling references and synthetic input for production. Validate against real downstream schemas, import a fixture twice, check deduplication and round-trip citations before claiming compatibility. Downstream schemas are unavailable here.
