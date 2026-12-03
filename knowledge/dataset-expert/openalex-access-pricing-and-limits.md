# OpenAlex access: API keys, budgets, rate limits, licence

Verified: 2026-12-03 (Authentication page last updated 29 Nov 2026; Pricing 29 Nov 2026; Example costs 15 Nov 2026; Errors 17 Nov 2026)

OpenAlex changed its access model several times in 2026: the per-second limits changed on 27 Jun 2026, new-account pacing applies to accounts created from 3 Nov 2026, and pulled works have been hidden since 19 Nov 2026. **Re-read these pages before every acquisition run.**

## Model: free data, metered API usage

- **The data is CC0 and free.** The Pricing page states that every record is released under CC0, "with no 'personal use only' carve-out and no permission to ask". You may store, index, display and redistribute it, commercially or not. The Terms of Service govern the *service*, not reuse of the data. Attribution is welcome but not required; "Data from OpenAlex (openalex.org), CC0" is suggested.
- **What you pay for is API usage**, priced per 1,000 calls:

  | Call type | Cost per 1,000 calls |
  |---|---|
  | Single entity by ID or DOI | free |
  | List + filter | $0.10 |
  | Search (`search` or any `.search` filter) | $1 |
  | `group_by` on a list | $0.10 |
  | `group_by` on a search | $1 |
  | Rerank add-on | +$1 |
  | Semantic search | $1 |
  | Cached PDF download | $10 |

- **Daily budgets:**
  - **No key:** $0.10/day, a tenth of the free-key budget.
  - **Free key:** $1/day, which buys for example 1,000 searches or 10,000 list calls.
  - Budgets reset at midnight UTC.
  - Paid options are prepaid usage and annual plans (Member $5,000/yr, Member+ $10,000/yr, Partner from $20,000/yr).
- **New accounts** spend their first $1 at no more than $0.10 per 5 minutes, which takes about 50 minutes of steady use. This does not apply to accounts created before 3 Nov 2026.
- **One app, one key.** Rotating several free keys to get past $1/day is not allowed.

## Keys

- **Getting a key:** create an account on openalex.org, or POST an email address to `https://api.openalex.org/api-keys`. With the POST route, the key works only after the owner clicks an emailed activation link; until then it returns `403 key_not_activated`. The docs tell agents to ask the user for their real address and never invent one.
- **Sending it:** use the `api_key=` query parameter or `Authorization: Bearer <key>`. The docs suggest keeping it in an `OPENALEX_API_KEY` environment variable or a `.env` file listed in `.gitignore`.
- **Rotation** is available in Settings, for example if a key leaks into a public repo.
- **The `mailto` "polite pool" is gone.** The Deprecations page says the `mailto` parameter is ignored and the polite pool has been "Replaced" by API keys. This settles the open question in `docs/academic-datasets.md`.

## Per-second limits and hard query limits

| Requests per second | No key (per IP) | Free key |
|---|---|---|
| All requests | 10 | 30 |
| Searches with more than 5 AND/OR/NOT operators | 1 | 2 |
| Filters with more than 10 `|` values on topic or concept IDs | 1 | 1 |
| Semantic search | 1 | 1 |

Hard limits per query:

- 100 OR values per filter
- `per_page` at most 100
- `sample` at most 10,000
- basic paging stops at 10,000 results
- cursor paging past page 1 needs a key

## 429 and other errors

From the Errors page:

- **A 429 body carries a `reason`:**
  - `requests_per_second`
  - `broad_boolean_query`
  - `wide_or_filter`
  - `semantic_search`
  - `first_dollar`
  - `daily_budget`
- For the per-second reasons, wait `Retry-After` (usually 1 s) and retry; a per-second 429 costs nothing and leaves the budget untouched. `daily_budget` means stop until midnight UTC.
- **Any 4xx/5xx response costs 0 credits.**
- `403 Plan upgrade required` (sync filters) will not change on retry.
- **Retry 500 and 503 with backoff.** For 503, honour `Retry-After`.
- **301 means a merged entity.** The API follows it and returns the surviving record.

**Usage headers:** `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Credits-Used` and `X-RateLimit-Reset`. `/rate-limit?api_key=...` is free to call.

## Observed anomaly (live, 2026-12-03)

Keyless calls from this session returned `x-ratelimit-limit-usd: 500` and `x-ratelimit-remaining-usd` of about 493, which contradicts the documented $0.10/day keyless budget. A search call reported `x-ratelimit-cost-usd: 0.001` (10 credits) and a list call `0.0001` (1 credit). Those per-call costs match the docs.

**The large budget is probably an artefact of this session's network egress. Plan with the documented numbers, not the headers.**

## How this applies to EDUINTEL

- **Budget the pull before running it.** Q-OA-core (about 5.5k records, 55 search pages) costs about $0.055 and fits even the keyless $0.10/day. Q-OA-broad (about 66k records, about 665 search pages) costs about $0.67 and needs a free key and cursor paging.
- **Keys and secrets:**
  - read the key from `OPENALEX_API_KEY`;
  - send it in the `Authorization` header, so it never appears in logged URLs;
  - strip `api_key` from any URL written to `data/metadata/manifest.json`;
  - never put the key in `netlify.toml`. The Netlify build never calls OpenAlex.
- **Remove `mailto=`** from any query templates copied from older tutorials.
- **The acquisition client must:**
  - throttle below 10 req/s without a key (below 1/s for broad Boolean searches);
  - branch on the 429 `reason` (see `api-limitations-retries-idempotence.md`);
  - abort cleanly on `daily_budget`, leaving a resumable checkpoint.
- **Licensing:** the CC0 statement covers OpenAlex's data. It does not settle the copyright of abstract text; see `data-licensing-summary.md`.

## Sources

- OpenAlex, Authentication: https://help.openalex.org/api/authentication/ (Verified: 2026-12-03)
- OpenAlex, Pricing (CC0 statement): https://help.openalex.org/access/pricing/ (Verified: 2026-12-03)
- OpenAlex, Example costs: https://help.openalex.org/access/example-costs/ (Verified: 2026-12-03)
- OpenAlex, Error handling: https://help.openalex.org/api/errors/ (Verified: 2026-12-03)
- OpenAlex, Deprecations (`mailto` ignored), via search excerpt: https://help.openalex.org/api/deprecations/ (Verified: 2026-12-03, excerpt only)
- Live headers from https://api.openalex.org/works (Verified: 2026-12-03)
