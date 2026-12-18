# Targeted research and incremental updates

Repo 1 returns observations, confidence, contradictions and missing evidence. Repo 2 owns prioritization and strategy. Repo 3 alone maintains creative styles. The [pre-change audit](OWNERSHIP-AUDIT.md) records the reasons for these boundaries.

## Try a complete offline exchange

From the repository root, activate .venv and run `python examples/exchange/demo.py`. The output directory under private/ contains the fictional request, reviewed observation batch, first response, correction, change list and updated response. The script creates an isolated database inside that directory. Use the regular CLI in the repository root for your own projects.

The demo starts from a packing problem with two candidate products. It answers nine questions across eight domains. One measurement is too old for a 30-day request. A child run adds one new source and a replacement observation. The eight other answers stay unchanged. These are prewritten synthetic inputs, not evidence about the real market.

## Request a research subset

Use an existing product run from research init or create a discovery run for a problem, niche, market or opportunity. Discovery has a subject ID and no product ID. It uses the targeted response workflow. Traditional 45-section reports remain product-specific.

```bash
umask 077
mkdir -p private
research discover examples/exchange/problem.json
# Set RUN to the returned ID
research scope "$RUN" --synthetic
research topics
research questions "$RUN" discovery --request-id demo --max-age-days 30 --synthetic > private/request.json
research answer "$RUN" private/request.json --synthetic > private/response.json
research check-response private/response.json --request private/request.json --synthetic
research answer "$RUN" private/request.json --synthetic --text
```

With no reviewed observations the answers are blocked. For real data use explicit synthetic=false and omit --synthetic. Choose a domain instead of discovery for a narrower template. Retain the requested questions only. Optional filters include entity, attribute, relation and permitted source labels. Set min_origins and max_age_days per question. Scope values must match exactly. Keep the question IDs stable when requesting updates. A request cannot grant source permission or enable spending.

## Attach reviewed observations

1. Import an authorized file using research import. Inspect research evidence RUN privately. Use an original evidence ID, never a row number or a duplicate. Run research plan RUN and the relevant skill to inspect source context.
2. Create a file matching [observations.v1](schemas/observations.v1.json). See the demo's observations.json for working examples. Bind an exact span to the entity, descriptive topic and summary. Document observed geography, date, verification date, basis, reliability, relevance, confidence and a review rationale. Use opaque independent origin labels, excluding personal identifiers. An optional public_reference is a safe lookup token. Never copy a private locator into it.
3. For numeric observations provide value, unit, date and applicable currency or time window. Use the currency code in the original span. Explicitly label estimates and assumptions. Missing amounts remain gaps. Review supplier comparability and denominators before interpreting the returned ranges.
4. Use supports and conflicts for related original evidence IDs. For corrections, put the prior **observation ID** in replaces. Write changes to a child run to preserve the original snapshot.

```bash
research observe "$RUN" private/observations.json --synthetic
research observations "$RUN" --synthetic
research update "$RUN" --synthetic
# Set CHILD to the new run ID and import any newly authorized evidence into CHILD
research observe "$CHILD" private/revision.json --synthetic
research changes "$CHILD" --synthetic
research answer "$CHILD" private/request.json --synthetic > private/updated.json
research check-response private/updated.json --request private/request.json --synthetic
```

Identical observations are reused. The shared store inherits existing evidence and observation IDs without new collection. A child keeps a snapshot of its parent's records at creation. Use refresh_questions to isolate unresolved work. The CLI does not send anything to another repository. Provider replay remains run-scoped. No network refresh, credential, scheduler or production receiver is implied.

## Read the response

- **Supported** means the configured origin minimum and review gates were met. It is not a market-wide conclusion or proof of authenticity.
- **Partial** means some eligible material exists alongside gaps, estimates, limited support or conflicting evidence.
- **Blocked** means no eligible observation can be returned. Respect expired, unreviewed and restricted material. Revalidate permission before each transfer.
- Age is calculated from the observation date in UTC. Collection, publication and review dates are distinct. A new review date cannot make old market data fresh.
- Observations with restricted linked material are withheld. Public responses include short spans and summaries. Inspect free text manually for privacy, source accuracy and strategic content before sharing. Origin labels, private locators and reviewer rationales stay private.
- check-response validates structure, references, dates, numeric ranges and optionally the original request. It cannot authenticate the sender. The recipient should reject synthetic responses in production and deduplicate by request, research version and observation ID.

## Compatibility

The four additive contracts are discovery.v1, observations.v1, targeted-request.v1 and targeted-response.v1 under schemas/. Application validators also check topic membership and cross-record rules. Existing product IDs include variant. Notes are stored separately and do not change evidence hashes. The earlier product ZIP stays at schema 1.0. Its historical section names remain readable. Strategic fields are withheld in new briefs. The private customers command now returns alphabetical themes and review_flags instead of priorities and applications. Existing coding files still load.

No MarketingStrategiest checkout was available for receiver testing. Verify the actual reader before automating transfer. When a request fails, check synthetic scope, source rights, exact spans, current topic names, units and dates. Never relax a permission to make a check pass.
