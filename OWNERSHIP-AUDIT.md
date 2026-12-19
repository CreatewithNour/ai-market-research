# Repository ownership audit • pre-implementation decision record

Repo 1 audit at local commit c7958d9. This update supersedes earlier scope and next-step recommendations where they conflict. The original gap analysis remains a historical baseline. The two Phase 7 regression fixes and local Git baseline are already in place. No runtime or schema changes accompany this audit.

## Ownership

Repo 1 discovers, extracts, normalizes, verifies, compares and delivers source-linked observations. It can summarize patterns, describe uncertainty and prioritize evidence checks. Repo 2 decides what to sell, to whom, with which message, benefit, positioning, offer or strategy. Repo 2 alone selects from the creative styles maintained exclusively by Repo 3. Repo 1 must neither recommend styles nor generate new ones. No additional strategic skills are proposed.

|Area|Retain in Repo 1|Reserved decision or correction|Evidence in checkout|
|---|---|---|---|
|Product|Documented features, mechanisms, limitations, supported benefits and attributed claims|Repo 2 ranks benefits and develops the value proposition. No final ranking found.|.agents/skills/product-intelligence/method.md, reporting.py TOPICS|
|Segmentation|Observed characteristics, needs, behaviors and situations, grouped with sample counts|Remove requests to infer strategic segments or personas. Report co-occurrence and sampling limits.|customers.py Code, consumer-insight/method.md step 4, brief section 20|
|Psychology|Attributed pains, beliefs, desires, objections, motivations, triggers and stated circumstances|Remove default strategic ordering. Repo 2 interprets priority and selects strategic jobs. Beliefs lack a dedicated code.|customers.py:14–60,149–180,283 and tests/test_customers.py:150|
|Market|Comparable demand series, time windows, supply and competitive signals|Repo 2 assigns awareness and sophistication levels. Qualitative research saturation remains a separate quality check.|customers.py:37,80, advertising-intelligence/method.md:6, reporting.py:36,79|
|Competitors|Observed positioning, claims, weaknesses and offers with conditions|Change “Differentiation Opportunity Register” to documented differences and evidence gaps. Our own positioning, differentiation and offers belong to Repo 2.|competitor-intelligence/method.md:18|
|Commercial|Dated prices, cost inputs, source, currency, units and missing values|No product selection or profitability verdict. Provider cost tracking is separate. Structured financial inputs remain incomplete.|models.py:24–49, providers.py:32–99|
|Advertising|Visible format, headline, demonstration, CTA, offer and supporting source|Remove “Advertising Opportunity Hypotheses” and inferred strategic intent from required outputs. No style library or production workflow found.|advertising-intelligence/method.md:6,18 and skills.py RULES|
|Quality|Source checks, authenticity, completeness, date, conflicts, duplicates and limitations|Retain research follow-up and review ordering. No release should imply verified authenticity based solely on a citation.|store.py:84+, consistency.py, reporting.py:213–393, research-validation/method.md|

Python paths refer to src/market_research/. Skill paths refer to .agents/skills/. Findings distinguish actual behavior from instructions.

## Conflicts and exposure

1. **Executed ranking.** customers.py prioritizes groups by purchase linkage, consequence and intensity alongside source quality. tests/test_customers.py explicitly expects objection before pain in one case. The result is a private review order, not a final marketing decision. It nevertheless embeds a preference Repo 2 should own. Keep independent counts and attributed intensity as descriptive columns. Use neutral ordering. Keep the validation queue separate and rank only by evidence risks.
2. **Export path for strategic advice.** Code.opportunity passes through applications to reporting.py:323–336 and section 39. The input is analyst supplied. A hypothesis tag cannot guarantee that free text stays descriptive. The earlier demo actually exports “Investigate handle fit by use case.” That sentence is a permitted research question. The Phase 7 demo contains no section 39 findings. Route such questions to research gaps and withhold strategic advice from new outputs. Preserve legacy v1 decoding and old packages.
3. **Instruction drift.** Consumer Insight asks for segment and awareness interpretations, advertising asks for inferred intent, competition asks for differentiation opportunities and search asks for seasonal opportunities. Replace these with observed group characteristics, explicit familiarity statements, observed ad elements, measured differences and seasonal patterns. Keep customer-reported progress and constraints. The audit found no evidence of final persona, product winner, pricing, profitability, targeting or style decisions in the reviewed artifacts.
4. **Free-text risk.** skills.py:103–126 and reporting.py Finding accept general assessment text. Numeric and span checks do not enforce role boundaries. Require descriptive finding types and a reviewer disposition before release. Preserve attributed competitor or customer recommendations as evidence, never present them as our own.

## Requests, incremental updates and identity

Current support is partial. Request in models.py accepts scope and context but lacks a typed Repo 2 request, question IDs and per-question disposition. store.py:59–78 inherits evidence on update. providers.py:37 scopes cache keys by run, so equivalent calls across updates may repeat. The provider budget key omits variant while customer and package product IDs include it. Preserve the existing budget grouping separately from public identity.

Before implementation agree with Repo 2 on these requirements.

- A versioned request carries request ID, existing project/product IDs, optional prior package and version, market, language, questions, freshness needs, approved sources, deadline and maximum spend. Return supported, partial or blocked results per question with cited evidence, conflicts, gaps and next research needs.
- Resolve previously authorized, current evidence first. Refresh only stale, missing, changed or disputed items. Reuse across runs only within the same authorized scope, subject, variant, locale, query, provider version, rights and retention window. Record reuse and cost. Expiry or revoked rights override a cache hit.
- Preserve the exact project, product, evidence and schema identifiers in existing artifacts. store.py:108 hashes the project and complete row. Do not silently add metadata to that hash input for unchanged rows. Link corrections with predecessor IDs and retain past snapshots subject to retention requirements. Track request, run and package identity independently.
- Both sampled v1 archives expose category, language, publication date, relation, rights and source. Private locators and collection timestamps are absent from this export. Provide an authorized public URL or safe source reference, collection time, observed geography, verification status, freshness basis and supporting or conflicting IDs. Never expose private paths, credentials or withheld content.
- Keep old v1 manifests and archives verifiable. Use a separately versioned successor for changes in field meaning. No receiver checkout was supplied. Actual interoperability is unverified.

## Acceptance gates and sequence

1. Freeze v1 fixtures and compare all legacy IDs and checksums. Re-run the garment demo with a cited competitor promise, a stated objection and a conflicting claim. Preserve quotes, associations and caveats while excluding our own recommendations, priority decisions and creative styles.
2. Separate evidence quality ordering from psychological ranking. Confirm that increasing emotional intensity cannot set marketing priority. Check each descriptive finding against original context, publication and collection dates, duplicate origins, geographic fit and opposing evidence. Unknown dates remain unknown.
3. Reissue an identical request and verify no new collection. Expire one permitted record and confirm only that item refreshes. Change rights or market and verify isolation. Preserve old IDs for unchanged evidence and explicit lineage for corrections.
4. Test partial answers, unavailable providers, cost caps, restricted counterevidence, synthetic rejection in production and idempotent downstream import against the real Repo 2 contract before claiming compatibility. No Repo 3 changes.

This audit used code inspection, current tests as implementation references and two existing synthetic archives. It did not rerun the test suite or execute live providers. No repository was modified.

## Creative Researcher scope review

Advertising Intelligence already covers ad hooks, formats and proof. Social Media Research covers organic sources. A separate concept generation skill would duplicate Repo 2. Treating public ad duration or the owner's brand assessment as verified profit would exceed the available evidence. Extend these worklists with a private observation index. Keep competitive patterns descriptive and any first-party result tied to a supplied measurement threshold. Leave creative adaptation, funnel and awareness assignments to Repo 2 and the style library to Repo 3.
