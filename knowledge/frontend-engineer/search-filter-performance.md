# Client-side search and filtering: debouncing, batched DOM updates, announced results

**Owner:** Interface (`frontend-engineer`) · **Verified:** 2026-12-03 against MDN (via Firecrawl)

The Explorer filters about 3,000 compact rows from `index.json` entirely in the browser: free-text search over titles, plus facets for taxonomy dimension, study design, population and year. There is no server. This note covers keeping the filter fast and accessible.

## 1. Debounce text input

[MDN glossary, Debounce](https://developer.mozilla.org/en-US/docs/Glossary/Debounce) defines debouncing as discarding events that fire close together and consolidating them into one call. It can run on the **leading edge** (first event, then ignore the rest) or the **trailing edge** (wait until events stop). MDN gives search-as-you-type as an example. It contrasts debouncing with [throttling](https://developer.mozilla.org/en-US/docs/Glossary/Throttle), which runs at most once per interval while events continue.

For a search box we want **trailing-edge debounce**: filter once the user pauses.

```js
// site/js/util.js
export function debounce(fn, wait = 150) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), wait);
  };
}
```

```js
// site/js/views/explorer.js
const q = form.querySelector("#q");
q.addEventListener("input", debounce(() => applyFilters(readForm(form)), 150));
form.addEventListener("change", () => applyFilters(readForm(form)));  // checkboxes/selects: immediate
form.addEventListener("submit", (e) => { e.preventDefault(); applyFilters(readForm(form)); });
```

150 ms is our starting value, not a standard. Measure it on a throttled mobile profile and adjust. Checkboxes and selects do not need debouncing: they produce one `change` event per action.

## 2. Make the filter itself cheap

- **Precompute, don't scan text.** `index.json` (built by `pipeline/export/`) carries per-row lowercase search keys (title plus canonical entity ids) and facet codes. The browser never tokenises abstracts. Full text is only in record shards, which the Explorer does not load.
- Build facet lookups once after load: `Map<code, Set<rowIndex>>`. Each facet filter is then a set intersection, and the text filter runs only on the remaining rows with `String.prototype.includes`.
- Recompute facet counts from the filtered rows in the same pass, so counts and results never disagree.
- Sorting uses `Intl.Collator` (created once) for titles, and numeric comparison for year.

## 3. Render in one batch with `DocumentFragment`

[MDN, DocumentFragment](https://developer.mozilla.org/en-US/docs/Web/API/DocumentFragment):

- A fragment is a minimal document object with **no parent**. It is not part of the active document tree, so changes to it do not affect the page.
- The usual pattern is to build a subtree inside a fragment, then append or insert the fragment into the DOM. That **moves** its children into the page and leaves the fragment empty.
- `document.createDocumentFragment()` creates one, and a `<template>` element's `.content` is a fragment.

```js
const rowTemplate = document.getElementById("result-row");   // <template> in index.html

function renderRows(rows, tbody, { limit = 50 } = {}) {
  const frag = document.createDocumentFragment();
  for (const r of rows.slice(0, limit)) {
    const tr = rowTemplate.content.firstElementChild.cloneNode(true);
    tr.querySelector(".title a").textContent = r.t;            // textContent, never innerHTML
    tr.querySelector(".title a").href = `#/record/${encodeURIComponent(r.id)}`;
    tr.querySelector(".year").textContent = r.y;
    tr.querySelector(".design").textContent = designLabel(r.d);
    frag.append(tr);
  }
  tbody.replaceChildren(frag);   // one insertion into the live DOM
}
```

- **Paginate**: render 50 rows with a "Show more" `<button>` (or numbered pages) instead of all 3,000. That keeps DOM size small at 360 px. Pagination buttons meet the 24 × 24 px target size (WCAG 2.5.8).
- Do not move focus when results update; the user is still typing.

## 4. Announce the result count

Screen-reader users cannot see the list change. Use one polite live region, as `semantic-html.md` shows:

```html
<p id="result-count" aria-live="polite"></p>
```

```js
function announce(n, total) {
  document.getElementById("result-count").textContent =
    `${n.toLocaleString()} of ${total.toLocaleString()} records match`;
}
```

- Update it **after** the debounced filter runs, not on every keystroke, so it is not read out repeatedly.
- The wording is a count of records in this corpus, never a claim about research ("312 records match", not "312 studies show"), per CLAUDE.md §9.
- Zero results: say so in the region and offer a "Clear filters" button.

## 5. Keep state in the URL

After filtering, write the state to the hash with `history.replaceState` (see `hash-routing.md`), so a filtered view can be bookmarked and shared without creating history entries per keystroke.

## How this applies to EDUINTEL

- `site/js/views/explorer.js` and `site/js/util.js` (Interface) implement the pattern above. `pipeline/export/` (Pipeline) must provide the precomputed search keys and facet codes in `index.json`. That shape is a contract owned by Architect (`static-json-data-contracts` skill).
- Performance check: on a 4× CPU-throttled Chromium profile, a filter pass plus render should feel instant. QA can measure `performance.now()` around `applyFilters` in Playwright; we set the pass/fail threshold after measuring, not from guesswork.
- Facet labels show the method behind them (for example "Study design (rule-based classifier)"), per CLAUDE.md §6.
- No user search terms are sent anywhere or stored beyond the URL hash; there is no analytics.

## Sources

- MDN glossary, Debounce: https://developer.mozilla.org/en-US/docs/Glossary/Debounce (Verified: 2026-12-03 via Firecrawl)
- MDN glossary, Throttle: https://developer.mozilla.org/en-US/docs/Glossary/Throttle (linked from the Debounce entry; not read in full today)
- MDN, DocumentFragment: https://developer.mozilla.org/en-US/docs/Web/API/DocumentFragment (Verified: 2026-12-03 via Firecrawl)
- W3C WCAG 2.2, 2.5.8 Target Size (Minimum) and 4.1.2 Name, Role, Value: https://www.w3.org/TR/WCAG22/ (Verified: 2026-12-03)
- Unverified here: the `aria-live` and `Intl.Collator` MDN pages were not re-read today; the 150 ms debounce and 50-row page size are our defaults to measure, not documented values.
