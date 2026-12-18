# Validation and handoff

Activate .venv at the repository root. Run `bash examples/report-demo.sh` for a fictional, limited example. Only the supplied fictional fixture has demo redistribution permission. Never use the example rights mapping to relabel private data.

## Private workflow

Use an existing run, the original analyst input files from [the research protocol](RESEARCH-METHODS.md) and optional [customer coding](CUSTOMERS.md). Omit absent flags and repeat --analysis for additional skills. Add --synthetic to run-scoped commands for test data.

```bash
umask 077
mkdir -p private
research skill "$RUN" research-validation
research validate "$RUN" --analysis private/product.json --coding private/customer.json
research skill "$RUN" research-brief
research report "$RUN" --analysis private/product.json --coding private/customer.json > private/report.json
research report "$RUN" --analysis private/product.json --coding private/customer.json --markdown > private/report.md
research export "$RUN" private/package.zip --analysis private/product.json --coding private/customer.json
research verify private/package.zip
```

Keep output paths unique. The ZIP writer rejects existing paths. Private reports can contain internal material. The raw input contains exact spans and must match the evidence in the same run. Include every relevant analysis, especially contrary findings. The system cannot detect files you omit. Bare records only establish coverage. Validation exits 2 for no findings and 1 for invalid inputs. A limited report contains explicit uncertainties. Needs review means the automatic checks found no listed gap. Neither status certifies truth or permission.

Use a concise field name such as specification, feature, benefit, mechanism, limitation, price, offer, hook, sophistication or intent. Field matching and category defaults are in reporting.py. Customer coding supplies the specialized customer sections. No generator infers absent claims, measurements, market size or customer statements. Each of the 45 sections contains a summary or an explicit gap. Verify subject, variant, location, dates, source independence, conflicts and commercial rights manually.

For a dispute tag the opposing annotation with classification contradiction and the same field as the disputed statement. The register lists other findings with matching fields as candidates for comparison. Matching fields do not establish logical disagreement. Keep both sides and document unresolved uncertainty. Restricted flagged counterevidence blocks export. No automated semantic contradiction detection is implied.

## Local transfer contract

The ZIP includes research-package.v1.json matching the [schema](schemas/research-package.v1.json), Markdown, JSON brief, evidence index, quality report, domain indexes where populated, and a SHA-256 manifest. The canonical package contains every referenced finding and source. The research version identifies the run. Findings have content-derived IDs. Sources retain platform, language, date, product relationship and rights. Private locators, full original records and analyst gap wording are omitted from handoff. Short cited spans are included. Only redistributable original records can contribute. Automatic pattern checks cover some obvious secrets and email addresses. Review all metadata and text for consent, personal information and sensitive content before any transfer.

Verification checks package structure, hashes and linked IDs locally. It cannot authenticate the publisher. Synthetic archives must never enter production. No package is sent automatically.

For MarketingStrategiest, map scope, identity and sections to brief.json and resolve finding_ids against findings for findings.json. Preserve evidence_id or maintain a reversible crosswalk. The receiving repository and schemas were unavailable. Before deployment test a double import, version rejection, synthetic rejection and round-trip citations against the actual consumer.
