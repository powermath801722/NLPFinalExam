# Hash routing: `location.hash`, `hashchange` and accessible view changes

**Owner:** Interface (`frontend-engineer`) · **Verified:** 2026-12-03 against MDN (via Firecrawl) and Netlify docs (via curl)

## Why hash routing

EDUINTEL is a single `site/index.html` with views for Overview, Explorer, Record, Trends, Gaps, Graph, Analyze and Methodology. With **hash URLs** (`/#/explorer?design=rct`, `/#/record/W123`), the server only ever receives `/`. That means:

- Netlify needs **no SPA rewrite rule**. With path routing (`/explorer`), a reload would 404 unless `/* /index.html 200` was added (see `knowledge/netlify-engineer/redirects-and-routing.md`).
- Deep links and the back button work on any static host, including `python -m http.server -d site`.
- The trade-off is less clean URLs. That is acceptable for a research tool.

## The two APIs

**`location.hash`** ([MDN, Location: hash](https://developer.mozilla.org/en-US/docs/Web/API/Location/hash)) returns the fragment **including** the leading `#`, or an empty string when there is none. The value is percent-encoded, so decode the parts you use.

**`hashchange`** ([MDN, Window: hashchange event](https://developer.mozilla.org/en-US/docs/Web/API/Window/hashchange_event)) fires when the fragment changes, for example from a link click, back/forward, or assigning `location.hash`. MDN notes it does **not** fire for `history.pushState()` or `history.replaceState()`. The event has `oldURL` and `newURL`.

## Router sketch

```js
// site/js/router.js
const routes = [
  { pattern: /^\/$/,               view: "overview" },
  { pattern: /^\/explorer$/,       view: "explorer" },
  { pattern: /^\/record\/(W\d+|E[DJ]\d+)$/, view: "record" },  // same id pattern as the JSON Schema
  { pattern: /^\/trends$/,         view: "trends" },
  { pattern: /^\/gaps$/,           view: "gaps" },
  { pattern: /^\/graph$/,          view: "graph" },
  { pattern: /^\/analyze$/,        view: "analyze" },
  { pattern: /^\/methodology$/,    view: "methodology" },
];

export function parseHash(hash = location.hash) {
  const raw = hash.replace(/^#/, "") || "/";
  const [path, query = ""] = raw.split("?");
  const params = new URLSearchParams(query);
  for (const r of routes) {
    const m = decodeURIComponent(path).match(r.pattern);
    if (m) return { view: r.view, args: m.slice(1), params };
  }
  return { view: "not-found", args: [], params };
}

async function render() {
  const route = parseHash();
  const main = document.getElementById("main");
  main.replaceChildren(await views[route.view](route));   // each view returns a node
  setActiveNav(route.view);
  focusHeading(main);
}

window.addEventListener("hashchange", render);
window.addEventListener("DOMContentLoaded", render);
```

Filter state lives in the hash query string (`#/explorer?q=tutor&design=rct&from=2020`), so filtered views can be shared and bookmarked. Update it with `history.replaceState(null, "", newHash)` while typing, so each keystroke does not create a history entry. Because `replaceState` does not fire `hashchange`, the Explorer re-renders its results directly instead of through the router. When the user moves to another view, assign `location.hash` so a history entry is created.

## Accessibility on route change

A hash route change does not reload the page, so screen readers get no "new page" cue and focus stays on the clicked link. To meet WCAG 2.4.3 (Focus Order) and keep users oriented:

```js
function focusHeading(main) {
  const h1 = main.querySelector("h1");
  if (!h1) return;
  h1.setAttribute("tabindex", "-1");      // focusable by script, not in tab order
  h1.focus({ preventScroll: true });
  h1.scrollIntoView({ block: "start" });   // respect prefers-reduced-motion (responsive-layout.md)
  document.title = `${h1.textContent} · EDUINTEL`;
}

function setActiveNav(view) {
  for (const a of document.querySelectorAll("nav a")) {
    if (a.getAttribute("href") === `#/${view === "overview" ? "" : view}`) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
}
```

- `document.title` changes per view, so history entries and tabs are distinguishable.
- `aria-current="page"` marks the active nav item. Style it visibly, not by colour alone.
- Sticky headers must not hide the focused `<h1>` (WCAG 2.4.11): set `scroll-padding-top` on `html`.
- An unknown route renders an in-app "Not found" view with an `<h1>` and a link home. It is not an HTTP 404, because the server never saw the fragment.

## Security

The hash is user-controlled input. Never pass it to `innerHTML`. Match it only against the route patterns above. Look record ids up in `index.json` and render with `textContent` (see `knowledge/software-architect/static-site-security.md`).

## How this applies to EDUINTEL

- `site/js/router.js` (Interface) owns the route table. Views live in `site/js/views/*.js`, each exporting an async function that returns a DOM node.
- `netlify.toml` needs **no** redirects for routing. If someone later switches to path URLs, Netlify must add `/* /index.html 200` in the same pull request (see `redirects-and-routing.md` in `knowledge/netlify-engineer/`).
- The Record view fetches only the shard named in `index.json` for that id (`fetch-json-error-handling.md`). A deep link to an unknown id shows "Record not found in this snapshot" plus the snapshot date.
- Playwright tests: load `/#/record/<id>` directly, use back/forward between Explorer and Record, and assert focus lands on the `<h1>` after each navigation.

## Sources

- MDN, Location: hash property: https://developer.mozilla.org/en-US/docs/Web/API/Location/hash (Verified: 2026-12-03 via Firecrawl)
- MDN, Window: hashchange event: https://developer.mozilla.org/en-US/docs/Web/API/Window/hashchange_event (Verified: 2026-12-03 via Firecrawl)
- Netlify, JavaScript SPAs and Rewrites and proxies (SPA rule `/* /index.html 200`): https://docs.netlify.com/build/configure-builds/javascript-spas/ and https://docs.netlify.com/manage/routing/redirects/rewrites-proxies/ (Verified: 2026-12-03 via curl; see `knowledge/netlify-engineer/redirects-and-routing.md`)
- W3C WCAG 2.2, 2.4.3 Focus Order and 2.4.11 Focus Not Obscured: https://www.w3.org/TR/WCAG22/ (Verified: 2026-12-03)
- Unverified here: the `aria-current` and `History.replaceState()` MDN pages were not re-read today. Both are standard; the router behaviour above should be confirmed by Playwright tests.
