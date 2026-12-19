# Creative Researcher

Advertising Intelligence uses authorized imports and analyst annotations. No live platform search runs. The reference library starts with True Nutra Plus, Resilia and RYZE Superfoods. The owner selected them for reported advertising success. Run `research brands` for the proposed areas to study. Verify the advertiser identity and account before recording any finding.

## Find and label examples

1. Define the product or subject, market, language, dates and sample limits. Search existing observations first. Check direct competitors, indirect alternatives, adjacent or unrelated reference brands, and viral organic creators separately. Record the actual product relation and avoid assuming that a reference brand competes with the product.
2. Review permitted exports or transcripts from Meta Ads Library, TikTok Creative Center, Google Ads Transparency Center, TikTok organic, Instagram Reels, YouTube Shorts and Pinterest. Check sponsorship, reposts and account attribution. Keep restricted records internal. Use one original record per item and retain its private locator.
3. Use the [observation protocol](EXCHANGE.md) with domain `advertising` for category `ad` and `social` for category `social`. Set entity to the verified brand or creator. Supply platform, stable opaque public_reference, observed_market and observed_on. Use the same identity across sources for the same item. Give different variants distinct IDs. Never put personal or private identifiers in public_reference.
4. Use `research topics` for field names. Record a short concept summary, visual, spoken and written hooks, format, story structure, pacing, editing, retention devices, product integration, proof, offer and CTA when visible. Describe attention, curiosity, connection and emotional cues literally. A delayed reveal is observable. Whether it held attention requires retention evidence. Separate stated pains, desires and objections in ad copy from independently sourced customer language.
5. Compare concept counts across comparable dates and samples. Each checked observed or confirmed concept summary counts once per matching reference after case and whitespace normalization. Check syndication manually. Counts describe the sample only. Flag emerging patterns, missing coverage or possible fatigue for further measurement. Leave causal explanations, JTBD priorities, 4U scoring, awareness, funnel stage, concept selection and scripts to Repo 2. Repo 3 owns styles.

## Search a run

Use an existing real run and replace the file paths with authorized inputs. Add `--synthetic` to each run command for demo data.

```bash
research import "$RUN" private/records.json --authorized
research skill "$RUN" advertising-intelligence
research skill "$RUN" social-media-research
research evidence "$RUN"
research observe "$RUN" private/observations.json
research creatives "$RUN" --max-age-days 90 --brand "RYZE Superfoods"
research creatives "$RUN" --max-age-days 90 --hook question --format demonstration --story reveal
research creatives "$RUN" --max-age-days 90 --tier strong_signal
research creatives "$RUN" --max-age-days 30 --benchmark USD 20 200 10
```

Search uses an exact normalized brand and substring matches on summaries. The private index includes review status, source, evidence IDs, observation IDs and exclusion counts. Inspect unverified rows before interpretation. Correct observations with `replaces` in a child run. Request only missing or stale evidence.

## Read the evidence tiers

- **unverified** covers ordinary observations, disputed or conflicting items, incomplete results and missed benchmarks. Inspect the measurements to distinguish a miss from missing evidence.
- **strong_signal** requires an analyst to document a checked, supported, direct, observed or confirmed `performance_signal`. Cite comparable public metrics or corroborated signals and explain the comparison in rationale. Record longevity, engagement and variants separately. Never infer sales from duration alone.
- **confirmed_winner** means a real ad met the supplied cost per acquisition (CPA) benchmark. The example uses USD 20 maximum spend per purchase, USD 200 minimum spend and 10 minimum purchases. Set thresholds before analysis. This does not establish profit.

For the last tier, verify the authorized first-party export manually. The engine trusts that review. Use source `first_party_ads`, exact relation, category ad and a single ad per record with the reference as a whitespace-delimited token in the text. Keep it internal. Attach one confirmed, checked, supported and direct pair for the same evidence ID, observation date and attribution period. Use `first_party_spend` with unit `spend` and a currency code, and `first_party_purchases` with unit `purchases` and a whole count. Multiple active pairs require review. Synthetic runs cannot establish a winner.

## Deliver evidence

Keep the index private. Use [targeted requests](EXCHANGE.md) for advertising or social and select only the questions needed. The existing rights, date, verification and scope checks govern release. Share permitted observations and their citations. The private tier and raw exports stay local.
