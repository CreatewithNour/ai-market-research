# Private customer intelligence

Activate the environment from README.md. For a synthetic example initialize examples/request.json and set RUN to its returned ID. Run from the repository root.

```bash
umask 077
mkdir -p private
research import "$RUN" examples/reviews.csv --authorized --synthetic
research skill "$RUN" voice-of-customer --synthetic
research skill "$RUN" consumer-insight --synthetic
research customers "$RUN" --synthetic
python examples/customer-coding.py "$RUN" > "private/$RUN-demo.json"
research customers "$RUN" --synthetic --coding "private/$RUN-demo.json"
```

This demo uses a fictional review. Expect two originals, one excluded duplicate and one low-confidence interpretation. The Spanish competitor entry remains unreviewed. No group has enough evidence to recommend stopping. Use the example generator only for this fixture.

## Analyst workflow

For authorized real data omit --synthetic. Use the [language](.agents/skills/voice-of-customer/method.md) and [insight](.agents/skills/consumer-insight/method.md) guides. The bank is generated from SQLite on demand. Keep a versioned private coding file per run and protect the output as carefully as the source database. No additional persistence occurs automatically.

- The bank includes original text, optional separate translations, source context, collection time in Unix seconds, relationship and usage restrictions. It includes candidate material from reviews, support, community, social, interviews and surveys. Confirm the speaker before coding. Advertising use defaults to unauthorized.
- Each language and product relationship has separate counts, question candidates and up to 100 normalized words or two- and three-word sequences ranked by document frequency. Punctuation and case are normalized. Segmentation is limited for languages without spaces. Use original spans for quotations.
- Follow [customer-coding.v1.json](schemas/customer-coding.v1.json). Supply one review per coded evidence ID, opaque independent origin, source family, confirmed market match, quality and justification. Use limited for uncertain context or provenance. Use supported only after checking authorship, relevance and context. Reuse origin labels across syndicated accounts. Avoid personally identifiable data.
- Assign one or more exact original spans, field names, consistent themes and rationales. Explain flags using explicit emotional wording, concrete consequences or a stated purchase link. Missing flags default to false. Keep uncertain judgments low confidence. Interpretation and application IDs link back to evidence. Opportunities remain hypotheses. The program checks scope and textual support, while reviewers determine meaning, source independence and permissions.

## Priority and stopping decisions

Within each product relationship and language, compare themes in descending order by confirmed market match across all supporting records, supported quality across all records, any explicit purchase link, any material consequence, any intense emotion, distinct source families, distinct origins and latest known publication date. Unknown dates rank last. This is a review order, not a prevalence estimate. Review minority risks separately.

The default baseline is 25 independent origins. Three further complete batches of 25 must each have at most one new theme, no new pain, desire, objection, contradiction or minority risk and supported market-matched evidence. Configure batch_size, stable_batches and max_new in the coding file. Returning origins count once at their latest observation. Two supported source families are required. Incomplete coding, unknown product relation, unresolved near matches or coded contradictions and minority risks prevent a stop recommendation. An exact duplicate contributes to the duplicate fraction only.

A candidate prompts human review of diminishing returns within that group. It never certifies market saturation or stops a collection job. Marginal cost is unknown because the offline ledger cannot attribute spend to coding batches. Check coverage, sample bias, independent origins and future collection cost before deciding.
