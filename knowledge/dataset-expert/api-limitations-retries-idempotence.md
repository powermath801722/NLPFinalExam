# API limitations, retries with backoff, and idempotent acquisition

Verified: 2026-12-03 (limits from each provider's docs; retry snippet tested locally with a fake transport)

## Documented limits

| Source | Per-second / concurrency | Other limits | Error signals |
|---|---|---|---|
| OpenAlex | 10 req/s no key (per IP), 30 with a free key. Broad Boolean searches (more than 5 operators): 1/s no key, 2/s key. | $0.10/day no key, $1/day key. `per_page` ≤ 100. Basic paging ≤ 10,000 results. URL ≤ 8,190 bytes. 5 s search time limit (`meta.timed_out`). | 429 with `reason` and `Retry-After`; 4xx/5xx cost nothing; 503 with `Retry-After`. |
| ERIC | **Not documented.** | `rows` ≤ 2000. | Treat 429/5xx as retryable (assumption). |
| Semantic Scholar | Key: 1 RPS. No key: shared pool, "may also be further throttled". | `/paper/search` and bulk caps (see `docs/academic-datasets.md`). | 429 observed live in earlier research. |
| Crossref | Public: 1/s and concurrency 1 for queries, 5/s for DOI lookups. Polite (`mailto`): 3/s and 10/s, concurrency 3. | Results headers `x-rate-limit-limit`, `x-rate-limit-interval`, `x-concurrency-limit`. | 429: slow down. 403: manual block. |

## Retry policy

**OpenAlex's Errors page:**

- Use exponential backoff on 429 and 5xx (wait 1 s, 2 s, 4 s ...).
- Set **30-second timeouts**.
- Do not retry client errors.
- Retrying a `403 Plan upgrade required` will not help.
- A `daily_budget` 429 means waiting until midnight UTC.

**Crossref's guidance:** after a 429, retry "at a lower rate or with fewer simultaneous requests", and back off when response times rise.

### Tested snippet

The transport is injected, so the same logic can wrap `requests`, `urllib` or a test double:

```python
import random, time

RETRYABLE = {429, 500, 502, 503, 504}
FATAL_429_REASONS = {"daily_budget"}          # OpenAlex: wait for midnight UTC, do not spin

class FatalAPIError(RuntimeError):
    pass

def fetch_with_retry(do_request, *, max_attempts=6, base=1.0, cap=60.0, sleep=time.sleep):
    """do_request() -> (status, headers, body). Use for idempotent GETs only."""
    for attempt in range(max_attempts):
        status, headers, body = do_request()
        if status == 200:
            return body
        if status == 429 and (body or {}).get("reason") in FATAL_429_REASONS:
            raise FatalAPIError(f"budget exhausted: {body}")
        if status not in RETRYABLE:
            raise FatalAPIError(f"HTTP {status}: {body}")   # 400/401/403/404: retrying won't help
        retry_after = headers.get("Retry-After")
        delay = float(retry_after) if retry_after else min(cap, base * 2 ** attempt)
        sleep(delay + random.uniform(0, 0.25 * delay))      # jitter
    raise FatalAPIError(f"gave up after {max_attempts} attempts (last HTTP {status})")
```

**Tests run on 2026-12-03:**

- A 503, then a 429 with `Retry-After: 1`, then a 200 returns the body after two sleeps of 1.0–1.25 s.
- A `daily_budget` 429 raises at once.
- A 400 raises at once.

The `Retry-After` header is assumed to be in seconds (OpenAlex documents seconds). An HTTP-date form would need parsing.

## Idempotence: make re-running the pull safe

All calls are GETs, which are naturally idempotent. The *pull* is idempotent only if its outputs are too:

1. **Deterministic page keys.** Save each raw page as `raw/<source>/<query_id>/page-<k>.json.gz`, keyed by query ID and page number. For cursor paging, key by sequence number and also record the cursor string. Write each page to a temporary file and rename it, so a crash never leaves a half-written page.
2. **Resume, don't restart.** Keep a checkpoint (the last completed page or cursor) in `data/metadata/`. On a `daily_budget` stop, the next run continues from the checkpoint instead of re-spending budget.
3. **Upsert by ID.** Merge records by source ID (`W…`, `EJ…`/`ED…`) and then by normalised DOI. Running the same page twice must not create duplicates.
4. **Stable ordering.** Sort final records by EDUINTEL ID before export. API order, especially relevance order, can change between runs.
5. **Freeze the snapshot.** Counts drift between calls, and OpenAlex changed its pulled-works default on 19 Nov 2026. The committed snapshot is the reproducible artefact; a re-pull is a new snapshot version.

## Other limitations to plan for

- **Truncation:**
  - OpenAlex `meta.timed_out: true` means incomplete results: abort or split the query.
  - OpenAlex list responses show only the first 100 authorships per work; the full list is on the single-work endpoint.
- **Schema gaps:**
  - ERIC omits empty fields;
  - Semantic Scholar may return `abstract: null` because of publisher elision;
  - Crossref abstracts appear only where the publisher deposited them.
- **Proxy and network:** in this environment some hosts are refused by the egress proxy. Separate network failures from API errors in the logs.

## How this applies to EDUINTEL

- **`pipeline/acquisition/http.py`:**
  - implement `fetch_with_retry` with a real transport;
  - set a 30 s timeout and an identifying `User-Agent` (project name only; the contact address comes from an environment variable);
  - send requests serially at no more than the slowest documented limit per source.
- **Logging and the manifest:**
  - log every attempt (status, `reason`, delay) and write the counts to `data/metadata/manifest.json` (HTTP status counts per query);
  - **a pull that ends with any `FatalAPIError` must exit non-zero** and must not overwrite the previous snapshot.
- **Unit tests** in `tests/unit/test_http_retry.py` reuse the fake-transport cases above.

## Sources

- OpenAlex, Error handling: https://help.openalex.org/api/errors/ (Verified: 2026-12-03)
- OpenAlex, Authentication (rate limits): https://help.openalex.org/api/authentication/ (Verified: 2026-12-03)
- OpenAlex, Search (URL length, time limit): https://help.openalex.org/api/searching/ (Verified: 2026-12-03)
- ERIC API spec: https://eric.ed.gov/api/eric-api.yaml (Verified: 2026-12-03)
- Semantic Scholar API product page: https://www.semanticscholar.org/product/api (Verified: 2026-12-03)
- Crossref Access and authentication: https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/ (Verified: 2026-12-03)
