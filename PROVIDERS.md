# Provider capability register • 2026-12-16 UTC

These are candidates for evaluation in implementation Phase 3. Priority groups describe rollout order only. Evidence comes from official repository snapshots linked below. No API calls, live integrations, commercial permissions or paid rates verified. A client method establishes an interface only. Cloud proxy returned CONNECT 403 for the documentation and pricing targets listed below, including on retry. Target URLs themselves may have moved.

|Candidate and evidence|What the source supports|Decision and outstanding checks|
|---|---|---|
|A • [Tavily](https://github.com/tavily-ai/tavily-python/blob/46505f1/README.md)|Search and extract in rate-limited keyless mode, API key for wider access. README cites 1,000 free credits/month for personal use.|Discovery only. Resolve original sources before citing. Do not assume personal allowance applies to agency work.|
|A • [Firecrawl](https://github.com/firecrawl/firecrawl/blob/b0d7f17/README.md)|URL scrape to Markdown, API key or keyless. README advertises 1,000 free monthly keyless credits.|Only permitted pages. Check rendering, add-on charges, extraction fidelity and commercial eligibility. No promise of marketplace access.|
|A • [Apify](https://github.com/apify/apify-client-python/blob/50c8e9d/README.md)|Token-authenticated Actor calls.|Approve each Actor, version, destination, input, dataset, retention and maximum spend separately. Reject unbounded jobs.|
|A • [Rainforest](https://www.rainforestapi.com/pricing)|Unverified. Intended Amazon product/review source.|Defer until marketplace, review availability, page depth and rights confirmed. Use authorized exports.|
|B • [Reddit](https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki)|Unverified. Intended thread and comment access.|Require documented commercial authorization, OAuth requirements and deletion synchronization before ingestion.|
|B • [YouTube](https://github.com/googleapis/google-api-python-client/blob/271f4cc/googleapiclient/discovery_cache/documents/youtube.v3.json)|Discovery document lists commentThreads.list with videoId, part, pageToken and maxResults 1–100, default 20 except ID lookup.|Verify quota, credentials, reply completeness, disabled comments, refresh and deletion rules. Report incomplete threads.|
|C • [DataForSEO](https://github.com/DataForSEO/PythonClient/blob/d7fc54f/dataforseo_client/api/keywords_data_api.py)|Client defines /v3/keywords_data/google_ads/search_volume/live.|Verify supported locales, date windows, batching and billing. Volume cannot establish sales.|
|Optional • [Serper](https://serper.dev/)|Unverified alternative for search.|Benchmark incremental unique relevant sources per dollar before adopting.|
|Optional • [Shopify](https://github.com/Shopify/shopify-api-js/blob/9dd9284/packages/admin-api-client/README.md)|Admin GraphQL client uses access token.|Check current supported client, version, merchant consent, protected data and minimal scopes. Prefer redacted exports.|
|Future • [Meta](https://github.com/facebook/facebook-python-business-sdk/blob/896b221/facebook_business/adobjects/adaccount.py)|AdAccount.get_insights and async variant.|Account permission required by design. No basis to claim competitor performance or public ad library coverage.|

No public ad or social scraping assumed. Use licensed ad captures or authorized exports for Meta, TikTok, Google, forums and other uncovered channels. Compare authorized first-party exports first. No additional subscription recommended.

## Activation gate for every row

All fields beyond the evidence above remain unknown. Before enabling, record dated primary sources for endpoint/version and availability, authentication and scopes, fields and supported sources, countries/languages, pagination, request limits, quotas, rates, billing increments, retries, commercial processing, storage, quotation, redistribution, retention and deletion. Recheck on terms changes. Require policy review and a separately authorized smoke test. Keep inaccessible sources disabled and show gaps.

Provisional configuration names from the brief, pending verification. Use secure settings only. No credentials required for offline work.

- TAVILY_API_KEY, FIRECRAWL_API_KEY, APIFY_API_TOKEN, RAINFOREST_API_KEY
- REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USER_AGENT, YOUTUBE_API_KEY
- DATAFORSEO_LOGIN, DATAFORSEO_PASSWORD, SERPER_API_KEY
- SHOPIFY_STORE_DOMAIN, SHOPIFY_ACCESS_TOKEN, META_ACCESS_TOKEN

## Cost model

Minimum subscriptions zero. Offline incremental external research API cost is USD 0 for every depth. Excludes compute, agent usage, licensing and labor. No defensible live USD total yet. For example, 300 accessible top-level YouTube threads would need at least three full 100-item pages for one video, before replies or retries. That is a request lower bound, never a cost ceiling.

For each provider sum maximum billable units × verified unit price, rounded to billing increments, plus applicable fixed fees, minimums, retries and add-ons. Separate recurring commitment from incremental run cost. Track actual, reserved, unresolved and avoided charges. Divide reconciled spend by collected and unique relevant counts separately, leaving zero denominators undefined.

## Public reference targets blocked during review

- https://developers.openai.com/codex/skills/
- https://docs.tavily.com/documentation/api-credits
- https://www.firecrawl.dev/pricing
- https://apify.com/pricing
- https://www.rainforestapi.com/pricing
- https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki
- https://developers.google.com/youtube/v3/docs/commentThreads/list
- https://dataforseo.com/pricing/keywords-data/google-ads-search-volume
- https://serper.dev/
- https://shopify.dev/docs/api/admin-graphql/latest/queries/orders
- https://developers.facebook.com/docs/marketing-api/insights/
- https://docs.firecrawl.dev/features/scrape
- https://docs.tavily.com/documentation/api-reference/endpoint/search
- https://docs.apify.com/api/v2
- https://www.rainforestapi.com/docs/product-data-api/parameters/reviews
- https://developers.google.com/youtube/terms/developer-policies
- https://www.thematicanalysis.net/doing-reflexive-ta/
- https://www.christenseninstitute.org/theory/jobs-to-be-done/

## Offline replay and future setup

Phase 3 supports simulated fixtures for the four priority candidates. The SDK examples above informed the simulations. These are local test contracts and carry no guarantee of production compatibility. The four pricing pages remained blocked by the proxy on retry.

|Candidate|Local response consumed|Future secret name|
|---|---|---|
|Tavily|results containing url and content|TAVILY_API_KEY|
|Firecrawl|success, data.markdown and data.metadata.sourceURL|FIRECRAWL_API_KEY|
|Apify|items containing url and text, specific to the example|APIFY_API_TOKEN|
|Rainforest|reviews containing url and body, hypothetical|RAINFOREST_API_KEY|

When ready, supply only the chosen credentials through secure environment settings. For local development use an ignored .env with restricted permissions. Never put values in .env.example, the repository, chat or CLI arguments. Run research providers from the project directory to check presence. Configured means a nonempty binding is present. It does not authenticate or test the token. All four live integrations remain disabled even if credentials are present.

Before connecting a live transport, resolve the activation gate above and separately approve any billable test. Verify credential destination, provider-specific pagination and errors, explicit fallback permissions, URL safety and retention. Never forward a query to a different live service based on the simulated fallback order. Apify additionally needs a vetted Actor and cost ceiling. Rainforest needs current authoritative product and review documentation.
