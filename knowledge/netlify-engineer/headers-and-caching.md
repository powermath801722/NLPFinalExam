# Custom headers and caching on Netlify

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

**Owner:** Netlify (`netlify-engineer`) · **Verified:** 2026-12-03 against docs.netlify.com

## Two ways to declare headers

From [Custom headers](https://docs.netlify.com/manage/routing/headers/):

1. A plain-text **`_headers`** file in the **publish directory** (`site/_headers`). Paths start at column 0; header lines are indented below them; `#` starts a comment; header names are case-insensitive.
2. **`[[headers]]`** tables in `netlify.toml` (TOML array of tables) with `for` (path) and `[headers.values]`. This form also supports headers for proxy redirects.

```text
# site/_headers
/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
```

```toml
# netlify.toml equivalent
[[headers]]
  for = "/*"
  [headers.values]
    X-Content-Type-Options = "nosniff"
    Referrer-Policy = "strict-origin-when-cross-origin"
```

Path matching: a `*` wildcard can appear anywhere inside a path segment and matches any character; a `:placeholder` must start a segment and does not match `/`; the two cannot share a segment. The docs use `/*` for "all pages on your site", so a trailing `/*` covers nested paths in practice, but confirm deeper patterns such as `/data/v/*` with `curl -sI` on a Deploy Preview. Header matching uses different rules from redirect splats.

Multi-value headers: repeat the header in `_headers`, or use a TOML multi-line string; Netlify joins them into one comma-separated header.

### Limitations that matter

- Custom headers apply **only to files Netlify serves from its own store**. They do not apply to proxied content, Functions or Edge Functions.
- Headers are **global** for all deploy contexts (workaround: copy a context-specific file to `site/_headers` in that context's build command).
- Netlify ignores attempts to set some headers it controls: `Accept-Ranges`, `Age`, `Allow`, `Alt-Svc`, `Connection`, `Content-Encoding`, `Content-Length`, `Content-Range`, `Date`, `Location` (use redirects), `Server`, `Set-Cookie` (may be overridden), `Trailer`, `Transfer-Encoding`, `Upgrade`.
- Rules Netlify cannot process are listed near the end of the deploy log and in the deploy summary but **do not fail the deploy** ([Build troubleshooting tips](https://docs.netlify.com/build/configure-builds/troubleshooting-tips/#post-processing)). A typo can therefore silently drop our CSP; check the summary after each header change.

## Default caching behaviour

From the [Caching overview](https://docs.netlify.com/build/caching/caching-overview/):

- Static asset responses are cached on Netlify's edge and **automatically invalidated whenever a deploy changes the content**. Static responses "can only change with new deploys", so the CDN treats them as fresh for up to one year and ignores attempts to set a shorter `max-age` for its own cache.
- Default headers for static assets when we set nothing:

```text
Netlify-CDN-Cache-Control: public, s-maxage=31536000, must-revalidate
Cache-Control: public, max-age=0, must-revalidate
```

So the **browser** revalidates every static file on every use by default (cheap 304s, but still a round trip per file), while the **CDN** keeps a copy until the next deploy.

- Header precedence for the CDN: `Netlify-CDN-Cache-Control` beats `CDN-Cache-Control`, which beats `Cache-Control`. `CDN-Cache-Control` and `Cache-Control` are passed downstream to other caches.
- Supported directives include `s-maxage`, `max-age`, `stale-while-revalidate` and Netlify's `durable` (the last two are mostly for function/proxy responses).
- Each new deploy invalidates the cache for its deploy context only (a new Deploy Preview build does not purge other previews). On-demand purge by site or cache tag is available.

## Immutable, versioned assets

Because the browser default is `max-age=0`, repeat visitors re-check every JSON shard. The standard fix is to make URLs content-addressed (a hash or snapshot version in the path) and give those paths a one-year `immutable` browser cache, while keeping HTML and the small "pointer" files revalidated.

```toml
# Versioned data and NLTK zips never change at the same URL
[[headers]]
  for = "/data/v/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"

[[headers]]
  for = "/nltk_data/*"
  [headers.values]
    Cache-Control = "public, max-age=31536000, immutable"
```

Caveats:
- `immutable` is only safe if the build **never** writes different bytes to an existing URL. The NLTK zip names must therefore include a version (for example `/nltk_data/3.9.4/vader_lexicon.zip`), or must not be marked immutable.
- `index.html`, `build_info.json` (which names the current data version) and `pyodide-worker.mjs` keep the default `max-age=0, must-revalidate`.
- Netlify docs warn that renamed hashed files can break tabs that were open across a deploy (see `static-publishing-and-deploys.md`).
- Pyodide itself comes from jsDelivr, which already sends `cache-control: public, max-age=31536000` and `access-control-allow-origin: *` for the pinned `v314.0.8` URLs (checked with curl, 2026-12-03).

## How this applies to EDUINTEL

- Choose **one** mechanism: `[[headers]]` in `netlify.toml` (reviewable in one file, supports comments). Do not also ship `site/_headers`, which avoids wondering which rule applied.
- Layout that makes caching easy: `site/data/build_info.json` (revalidated) → points to `site/data/v/<snapshot-hash>/...` (immutable).
- Security headers (CSP, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`) go under `for = "/*"`. The CSP text is owned by the architect (`knowledge/software-architect/static-site-security.md`) and must allow `https://cdn.jsdelivr.net` and `'wasm-unsafe-eval'` for Pyodide.
- After each deploy, verify with `curl -sI https://<site>/data/build_info.json` and one versioned shard; record the observed headers in the QA report.

## Sources

- Custom headers: https://docs.netlify.com/manage/routing/headers/ (Verified: 2026-12-03)
- File-based configuration (Headers): https://docs.netlify.com/build/configure-builds/file-based-configuration/#headers (Verified: 2026-12-03)
- Caching overview: https://docs.netlify.com/build/caching/caching-overview/ (Verified: 2026-12-03)
- Build troubleshooting tips (post processing): https://docs.netlify.com/build/configure-builds/troubleshooting-tips/ (Verified: 2026-12-03)
- jsDelivr response headers for `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs`, checked with `curl -sI` (Verified: 2026-12-03)
