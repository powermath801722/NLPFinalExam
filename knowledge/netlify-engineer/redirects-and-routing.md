# Redirects and routing for a static SPA (and why hash routing needs none)

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

**Owner:** Netlify (`netlify-engineer`) · **Verified:** 2026-12-03 against docs.netlify.com

## Two places to declare rules

From the [Redirects overview](https://docs.netlify.com/manage/routing/redirects/overview/):

- A **`_redirects`** file (no extension) in the publish directory: one rule per line, `from to [status][!] [conditions]`; `#` comments; paths are case-sensitive; special characters must be URL-encoded.
- **`[[redirects]]`** tables in `netlify.toml` with `from`, `to`, `status` (default 301), `force` (default `false`), optional `query`, `conditions` and `[redirects.headers]`.
- **Processing order:** the first matching rule wins, reading top to bottom, and "Rules in the `_redirects` file are always processed first, followed by rules in the Netlify configuration file". Edge functions run before redirects.
- If the serialized rule set is too large the deploy might fail (no size given).

```toml
[[redirects]]
  from   = "/old-path"
  to     = "/new-path"
  status = 301
```

## Rewrites (status 200) and the SPA fallback

A rule with status `200` is a **rewrite**: the address bar keeps the requested URL while Netlify serves another file ([Rewrites and proxies](https://docs.netlify.com/manage/routing/redirects/rewrites-proxies/)). For apps that use `history.pushState` for clean URLs, Netlify documents this fallback, "typically the last rule listed":

```text
# site/_redirects
/*    /index.html   200
```

```toml
[[redirects]]
  from   = "/*"
  to     = "/index.html"
  status = 200
```

**Shadowing:** by default a rule does not apply when a real file exists at the requested path, so `/data/x.json` is still served as JSON even with the `/*` rule. Appending `!` (or `force = true`) applies the rule even when a file exists; that is almost never wanted for an SPA fallback.

The SPA build page states the requirement explicitly: an SPA using `pushState` "must add a rewrite rule" or deep links return 404 ([JavaScript SPAs](https://docs.netlify.com/build/configure-builds/javascript-spas/)).

## Why EDUINTEL probably needs no redirect at all

Our routing design (owned by Interface, see `knowledge/frontend-engineer/hash-routing.md`) uses **hash URLs** such as `/#/explorer?topic=assessment` or `/#/record/W123`. The fragment after `#` is never sent to the server, so every deep link is a request for `/` (that is, `index.html`), which exists. No rewrite rule is needed, and a stray `/*` fallback would have a cost:

- A missing JSON shard (`/data/v/<hash>/records-099.json`) would be **rewritten to `index.html` with status 200** only if the file truly does not exist. The front end would then try to parse HTML as JSON and fail with a confusing `SyntaxError` instead of a clean 404. Without the fallback rule, the fetch gets an honest 404 that `fetchJSON()` can report.

Rules we might still want:

| Need | Rule |
|---|---|
| Custom 404 page | No rule needed: "If you add a `404.html` page to your site, it will be picked up and displayed automatically for any failed paths" ([Redirect options, Custom 404 page handling](https://docs.netlify.com/manage/routing/redirects/redirect-options/#custom-404-page-handling)). Put it at `site/404.html` and confirm with `curl -sI` that missing paths still return status 404. |
| Old URL moved after a redesign | `from = "/methodology.html"`, `to = "/#/methodology"`, `status = 301` |
| Netlify subdomain → custom domain | documented example: `from = "https://<site>.netlify.app"`, `to = "https://<domain>"`, `status = 301`, `force = true` (only if we buy a domain; we probably will not) |

## Other relevant rewrite limits

From [Rewrites and proxies](https://docs.netlify.com/manage/routing/redirects/rewrites-proxies/): proxy rewrites time out after 26 seconds; rewrites between sites of different teams are not allowed; infinite loops are ignored; relative asset paths can break under rewrites (use absolute paths or a `<base>` tag). None of these apply to us as long as we do not proxy.

## How this applies to EDUINTEL

- Default plan: **no `_redirects` file and no `[[redirects]]`**. Hash routing makes every deep link resolve to `/`.
- If the team ever switches to `history.pushState` URLs, add the documented `/*  /index.html  200` rule as the last rule, and make `fetchJSON()` check `Content-Type: application/json` before parsing so a shadowing miss cannot masquerade as data.
- Do not proxy OpenAlex or ERIC through Netlify redirects: acquisition is a developer-run script and the deployed site makes no API calls.
- QA check after deploy: `curl -sI https://<site>/data/v/<hash>/does-not-exist.json` must return **404**, not 200.

## Sources

- Redirects overview: https://docs.netlify.com/manage/routing/redirects/overview/ (Verified: 2026-12-03)
- Rewrites and proxies (history pushState, shadowing, limits): https://docs.netlify.com/manage/routing/redirects/rewrites-proxies/ (Verified: 2026-12-03)
- JavaScript SPAs: https://docs.netlify.com/build/configure-builds/javascript-spas/ (Verified: 2026-12-03)
- File-based configuration (Redirects): https://docs.netlify.com/build/configure-builds/file-based-configuration/#redirects (Verified: 2026-12-03)
- Redirect options (custom 404 page handling): https://docs.netlify.com/manage/routing/redirects/redirect-options/ (Verified: 2026-12-03)
