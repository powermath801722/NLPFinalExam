# Knowledge base: Interface (`frontend-engineer`)

Reference notes for EDUINTEL's accessible, responsive, vanilla-JS static app: WCAG 2.2 AA intent, semantic HTML, layout, the Pyodide module worker, hash routing, client-side filtering and data fetching. External facts were verified on **2026-12-03**: the W3C WCAG 2.2 Recommendation and MDN via Firecrawl, Netlify and Pyodide docs via curl. Each note ends with "How this applies to EDUINTEL".

| Note | One line |
|---|---|
| [wcag-22-key-criteria.md](wcag-22-key-criteria.md) | The ten WCAG 2.2 criteria that matter most here (1.1.1, 1.3.1, 1.4.3, 1.4.11, 2.1.1, 2.4.3, 2.4.7, 2.4.11, 2.5.8, 4.1.2), with checks and a test protocol. |
| [semantic-html.md](semantic-html.md) | Landmarks, one `<h1>` per view, data tables with `<caption>`/`<th scope>`/`aria-sort`, and labelled forms with `<fieldset>`/`<legend>`. |
| [responsive-layout.md](responsive-layout.md) | Viewport meta without zoom blocking, grid vs flexbox, mobile-first media queries, `prefers-reduced-motion` and `prefers-color-scheme` at 360 px and up. |
| [web-workers.md](web-workers.md) | Module worker for Pyodide (`/js/pyodide-worker.mjs`), the message protocol, structured-clone limits, errors and timeouts. |
| [hash-routing.md](hash-routing.md) | `location.hash` + `hashchange` router (no Netlify rewrite needed), filter state in the hash, focus to `<h1>` on every view change. |
| [search-filter-performance.md](search-filter-performance.md) | Debounced search, precomputed facet indexes, `DocumentFragment` batch rendering, pagination and a polite live-region result count. |
| [fetch-json-error-handling.md](fetch-json-error-handling.md) | One `fetchJSON()` helper: `response.ok`, `json()` parse errors, `schema_version` checks, stale-deploy 404s and `AbortController`. |

Related notes elsewhere: `knowledge/software-architect/static-data-architecture.md` (file layout and budgets), `pyodide-constraints.md` and `static-site-security.md` (CSP); `knowledge/netlify-engineer/headers-and-caching.md` and `redirects-and-routing.md`.

## Open items

- WCAG "Understanding" documents were not read in full; the notes rely on the normative criterion text.
- The MDN `<label>` page's Accessibility section was not captured in full.
- Not re-read today (standard, but confirm before relying on edge cases): `aria-current`, `aria-live`, `History.replaceState()`, `matchMedia()`, `color-scheme`, `Intl.Collator`, the `AbortError` name, and Pyodide's `to_js` conversion options.
- Numeric defaults (150 ms debounce, 50 rows per page, 48rem breakpoint, 60 s worker timeout) are starting values to measure, not documented figures.
