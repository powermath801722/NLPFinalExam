# Fetching static JSON safely: `fetch`, `response.ok`, `json()` errors and stale deploys

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

**Owner:** Interface (`frontend-engineer`) · **Verified:** 2026-12-03 against MDN (via Firecrawl)

All EDUINTEL data comes from same-origin static files in `site/data/` (layout in `knowledge/software-architect/static-data-architecture.md`). One helper in `site/js/data.js` does every fetch, so error handling and user messages are consistent.

## What `fetch()` does and does not reject on

From [MDN, Using the Fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch) and [MDN, `fetch()`](https://developer.mozilla.org/en-US/docs/Web/API/Window/fetch):

- The promise **rejects** (throws a `TypeError`) on a network error or a malformed or unsupported URL scheme.
- It **resolves** for HTTP error statuses such as 404 or 500. You must check `response.ok` (true for status 200–299) and `response.status` yourself. MDN's example is `if (!response.ok) throw new Error(\`Response status: ${response.status}\`)`.
- `response.json()` returns a promise that **rejects if the body is not valid JSON**. Other body readers are `text()`, `blob()`, `arrayBuffer()` and `formData()`. A body can be read only once.
- Requests can be cancelled with an `AbortController`: pass its `signal` in the options and call `abort()`.

## The helper

```js
// site/js/data.js
export class DataError extends Error {
  constructor(kind, url, detail) {
    super(`${kind}: ${url}${detail ? ` (${detail})` : ""}`);
    this.kind = kind;      // "network" | "http" | "parse" | "schema" | "stale" | "aborted"
    this.url = url;
  }
}

const SUPPORTED_SCHEMA = 1;   // bump together with schemas/ and pipeline/export/

export async function fetchJSON(url, { signal, expectSchema = SUPPORTED_SCHEMA } = {}) {
  let response;
  try {
    response = await fetch(url, { signal, headers: { Accept: "application/json" } });
  } catch (err) {
    if (err.name === "AbortError") throw new DataError("aborted", url);
    throw new DataError("network", url, err.message);
  }
  if (!response.ok) {
    // A 404 under /data/v/<hash>/ after a deploy means this tab is running an old build.
    const kind = response.status === 404 && url.includes("/data/v/") ? "stale" : "http";
    throw new DataError(kind, url, `status ${response.status}`);
  }
  let data;
  try {
    data = await response.json();
  } catch (err) {
    throw new DataError("parse", url, err.message);
  }
  if (data?.schema_version !== expectSchema) {
    throw new DataError("schema", url, `schema_version ${data?.schema_version}, expected ${expectSchema}`);
  }
  return data;
}
```

Bootstrapping goes through the tiny, always-revalidated `build_info.json`, then the immutable versioned folder:

```js
export async function loadBuild() {
  const info = await fetchJSON("/data/build_info.json");
  const base = `/data/v/${encodeURIComponent(info.data_version)}/`;
  return { info, get: (name, opts) => fetchJSON(base + name, opts) };
}
```

## Turning errors into UI

| `kind` | Likely cause | What the user sees |
|---|---|---|
| `network` | offline, DNS, CSP block | "Couldn't reach EDUINTEL's data. Check your connection and try again." + Retry button |
| `http` | missing file, server error | "This data file is unavailable (status 404)." + link to Methodology |
| `stale` | a new deploy replaced `v/<hash>/` | "EDUINTEL was updated. Reload to see the latest snapshot." + Reload button |
| `parse` / `schema` | broken build or mismatched JS and data | "The data could not be read. Please report this." (and a `console.error` with the URL) |
| `aborted` | user navigated away | nothing; ignore it |

- Put messages in the view's content area with a heading, and also in a polite live region, so they are announced (WCAG 4.1.2 status intent).
- Never show raw stack traces in the UI. Never retry silently in a loop; one Retry button is enough.
- Errors come from our own data files, but still render messages with `textContent`.

## Cancelling stale requests

When the user moves from one record to another quickly, abort the previous shard fetch so a slow old response cannot overwrite the new view:

```js
let controller;
export async function showRecord(id, getShard) {
  controller?.abort();
  controller = new AbortController();
  try {
    const shard = await getShard(shardFor(id), { signal: controller.signal });
    return shard.records.find((r) => r.id === id) ?? null;
  } catch (e) {
    if (e.kind === "aborted") return undefined;   // superseded; render nothing
    throw e;
  }
}
```

## Caching interplay

Netlify's default browser caching is `max-age=0, must-revalidate`. The netlify-engineer's annotated `netlify.toml` marks `/data/v/*` as immutable for a year. So `build_info.json` is always revalidated, and versioned files are fetched once (`knowledge/netlify-engineer/headers-and-caching.md`). Do not add cache-busting query strings; the hash folder already does that job.

## How this applies to EDUINTEL

- Every view uses `loadBuild().get(...)`; no other module calls `fetch` for data. The Pyodide worker's NLTK zip fetches are the only other same-origin fetches, owned by Pyodide.
- `schema_version` is checked on every file, so a mismatched deploy fails loudly instead of rendering wrong numbers (Architect's contract rule in `json-schema-data-contracts.md`).
- The footer shows `info.snapshot` and `info.pipeline` from `build_info.json`, so every screen states which snapshot it describes.
- Playwright tests: block `/data/v/*/index.json` (expect the `http` message), serve invalid JSON (expect `parse`), and go offline (expect `network`). In each case assert that no uncaught console errors occur.

## Sources

- MDN, Using the Fetch API: https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch (Verified: 2026-12-03 via Firecrawl)
- MDN, Window: `fetch()` method: https://developer.mozilla.org/en-US/docs/Web/API/Window/fetch (Verified: 2026-12-03 via Firecrawl)
- MDN, Response: `ok` and `json()`: https://developer.mozilla.org/en-US/docs/Web/API/Response/ok and https://developer.mozilla.org/en-US/docs/Web/API/Response/json (Verified: 2026-12-03 via Firecrawl)
- Netlify, Caching overview (default `Cache-Control`): https://docs.netlify.com/build/caching/caching-overview/ (Verified: 2026-12-03 via curl)
- Unverified here: the exact `DOMException` name for an aborted fetch (`AbortError`) was not re-read on MDN's `AbortController` page today; QA should confirm it in a test.
