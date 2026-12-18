# Phase 7 • offline readiness and security review

## Reproduce the demonstration

From the repository root with Python 3.12 and uv, run the following. First installation requires the locked dependencies or an existing package cache.

```bash
export UV_CACHE_DIR=/tmp/research-cache
uv sync --locked
source .venv/bin/activate
pytest -q
python examples/garment_bag.py
```

The last command prints the location of run-summary.json in a fresh ignored directory under private/. From that directory run `research verify research-package.zip`. Only the ZIP and its matching synthetic brief are intended for demo distribution. Keep the rest private. No account or API key is required. See README.md for real authorized imports, PROVIDERS.md for future credentials, CUSTOMERS.md for coding, and REPORTING.md for release procedures.

## What this run demonstrates

The fictional Fold A garment travel bag is compared with model B and a suitcase workaround. The runner creates a separate synthetic database, generates eight US English queries, imports 13 rows, builds all twelve skill worklists, validates prewritten observations and customer coding, compiles private and filtered reports and verifies the ZIP. A mirrored review and a private support message are excluded from release. The archive has 11 eligible originals, 24 findings, 45 headings and an unresolved 52 cm versus 48 cm folded width. The correct decision is to verify the variant and measurement before using either figure. A competing strap complaint remains attributable to model B. The Spanish review stays in its own language group. No group warrants a saturation recommendation.

This is a deterministic integration test. The interpretations are supplied fixtures. It does not evaluate model judgment, agent discovery or autonomous web research. All sources, prices, quotations and measurements are fictional. No live advertising, demand, profitability or product claims follow from the demo.

## Security findings and limits

- Import mappings previously allowed an omitted rights column to be replaced by an exportable default. Explicit internal rights now dominate mapped aliases and defaults. Duplicate JSON keys, ambiguous mappings and dataset conflicts fail closed. Existing old databases were not rewritten. Recheck prior permissions against original files and reimport into fresh runs before reuse. An omitted or mislabeled source permission cannot be recovered automatically.
- A literal citation previously allowed a different numerical assessment. The new check compares digit quantities in the cited span and assessment, including exact conversions for supported units. It checks selected English attribute labels and simple negation cues for factual statements. It cannot establish full semantic entailment, detect every language, bind all dimensions in a multi-value statement or validate all unit systems. Human review remains necessary. An ambiguous or valid paraphrase can be rejected. Use a narrower exact span and inspect the claim.
- Formula cells are rejected. Saved HTML is parsed locally and active elements stripped. An adversarial support string is treated as data by the offline runner. This does not certify model resistance to instructions embedded in source text. No live URL retrieval is enabled. Revalidate DNS, redirects, provider terms and credentials before adding outbound requests.
- Local databases, caches and analyst files are unencrypted. Use a private workstation and access-controlled storage. Review metadata, free text, rights and secret exposure manually before any transfer. Automated deletion across historical packages, signed provenance and recipient revocation are outstanding. Maintain a register of recipients and copies for any authorized transfer. Never place secrets in test fixtures, commands or tracked files.
- Tests cover budget concurrency, unresolved charges and synthetic-only provider fallback. No real API authorization, commercial licensing, autonomous skill discovery or MarketingStrategiest import was tested. Do not send synthetic packages to production.

## Troubleshooting

|Symptom|Check|
|---|---|
|research command missing|Activate the project environment and run uv sync --locked in the repository root.|
|Unknown run|Use the original working directory, exact run ID and matching synthetic flag. The standalone demo isolates its database under the output directory.|
|Rejected import|Check column names, authorization, duplicate JSON keys, conflicting dataset flags, explicit rights, file size and spreadsheet formulas.|
|Rejected analysis|Compare the exact source passage, numbers, units, product relationship and negation. Check whether the citation is a duplicate or belongs to a different run.|
|Validation exits 2|No eligible findings were supplied. Provide the original analyst inputs and ensure the scope matches.|
|Export blocked|Check restricted counterevidence, privacy flags and destination filename. Preserve restrictions. Review excluded records before any release.|
|Provider configured but inactive|Credential presence is informational. Live adapters remain deferred.|

## Offline upgrade check

See [targeted requests](EXCHANGE.md) and [the implementation manifest](IMPLEMENTATION.md). Treat raw observations and local databases as private. Share only reviewed responses. Scope, date, permission and consistency checks cannot establish lawful use, stop all sensitive text, or guarantee that sources are independent. If authorization changes, stop distribution and re-audit prior responses and inherited evidence. No automatic revocation, provider refresh or cross-repository transport is enabled.
