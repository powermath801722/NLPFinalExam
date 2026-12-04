# Semantic HTML: landmarks, headings, data tables and labelled forms

**Owner:** Interface (`frontend-engineer`) · **Verified:** 2026-12-03 against MDN (via Firecrawl)

## Why semantics first

MDN's structuring guide explains that sighted users rely on colour and size to find navigation and main content, while screen-reader users rely on the element types: assistive technologies "can recognize those elements and help with tasks like 'find the main navigation', or 'find the main content'" ([MDN, Structuring documents](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content/Structuring_documents)). Using the right element is also how we satisfy WCAG 1.3.1 and 4.1.2 without extra ARIA.

## Landmarks

MDN's definitions (paraphrased):

| Element | Use |
|---|---|
| `<header>` | introductory content; global header when a child of `<body>` |
| `<nav>` | the page's main navigation (not every group of links) |
| `<main>` | content unique to this page; use **once**, directly inside `<body>` |
| `<article>` | self-contained content that makes sense on its own |
| `<section>` | a thematic group or one piece of functionality; start it with a heading |
| `<aside>` | indirectly related content (glossary, related links), often inside `<main>` |
| `<footer>` | end content for the page |

```html
<body>
  <a class="skip-link" href="#main">Skip to main content</a>
  <header>
    <p class="site-title">EDUINTEL</p>
    <nav aria-label="Primary">
      <ul>
        <li><a href="#/explorer">Explorer</a></li>
        <li><a href="#/trends">Trends</a></li>
        <li><a href="#/analyze">Analyze your own research</a></li>
        <li><a href="#/methodology">Methodology</a></li>
      </ul>
    </nav>
  </header>
  <main id="main" tabindex="-1"><!-- the router renders one view here --></main>
  <footer><p>Data snapshot <time datetime="2026-12-01">1 Dec 2026</time> · CC0 metadata from OpenAlex</p></footer>
</body>
```

The skip link and `main` landmark are a common pattern; the `aria-label` on `<nav>` distinguishes it if a second `<nav>` (pagination) appears.

## Headings

One `<h1>` per view (the view title), then `<h2>` for sections, without skipping levels for styling. The router moves focus to the view's `<h1>` after navigation (see `hash-routing.md`), so screen-reader users hear where they are.

## Data tables

From [MDN, `<th>`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/th): `<th>` marks a header cell; `scope` says which cells it applies to: `row`, `col`, `rowgroup` or `colgroup`. Without a valid `scope`, browsers guess. `abbr` gives a short alternative label that screen readers may use; `headers` links a cell to header ids in complex tables.

```html
<table>
  <caption>Records per year by study design (n = 2,948)</caption>
  <thead>
    <tr>
      <th scope="col">Year</th>
      <th scope="col">Experimental</th>
      <th scope="col">Quasi-experimental</th>
      <th scope="col" abbr="Qual.">Qualitative</th>
    </tr>
  </thead>
  <tbody>
    <tr><th scope="row">2024</th><td>41</td><td>63</td><td>88</td></tr>
  </tbody>
</table>
```

- `<caption>` is the table's name; include the `n` and the snapshot so a screenshot is self-explanatory.
- Sortable columns: put a `<button>` inside the `<th>` and set `aria-sort="ascending"` or `"descending"` on the `<th>` of the **one** currently sorted column. MDN: the attribute only informs assistive technology and "doesn't have any impact on the actual sort order". Move it when the sort column changes.
- The chart-alternative tables from WCAG 1.1.1 use the same markup.

## Forms and labels

[MDN, `<label>`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/label): the label element "represents a caption for an item in a user interface", associated with a control through `for`/`id` (or by wrapping the control).

```html
<form role="search" id="explorer-filters">
  <label for="q">Search titles and abstracts</label>
  <input id="q" name="q" type="search" autocomplete="off">

  <fieldset>
    <legend>Study design</legend>
    <label><input type="checkbox" name="design" value="experimental"> Experimental</label>
    <label><input type="checkbox" name="design" value="qualitative"> Qualitative</label>
  </fieldset>

  <label for="year-from">From year</label>
  <select id="year-from" name="from"><option>2015</option><!-- … --></select>
</form>
<p id="result-count" aria-live="polite"></p>
```

- Placeholder text is not a label.
- Group related checkboxes with `<fieldset>`/`<legend>` so the group name is announced.
- The "Analyze your own research" textarea needs a visible label and a hint: `aria-describedby` pointing at "Your text stays in your browser and is not uploaded."

## How this applies to EDUINTEL

- `site/index.html` provides the landmark skeleton; views render inside `<main>` only.
- Every data table, including chart alternatives and the evaluation table (P/R/F1, kappa), uses `<caption>` and `<th scope>`.
- Filters use native inputs in a `<form role="search">`; JS enhances them (debounced filtering) but they stay labelled and keyboard-operable.
- Render record text with `textContent` (not `innerHTML`) so that semantics and security agree (`knowledge/software-architect/static-site-security.md`).

## Sources

- MDN, Structuring documents (landmark elements): https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content/Structuring_documents (Verified: 2026-12-03 via Firecrawl)
- MDN, `<th>`: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/th (Verified: 2026-12-03 via Firecrawl)
- MDN, `<label>`: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/label (Verified: 2026-12-03 via Firecrawl; the page's Accessibility section was not captured in full)
- MDN, ARIA `aria-sort`: https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-sort (Verified: 2026-12-03 via Firecrawl)
- MDN, `<fieldset>`: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/fieldset (Verified: 2026-12-03 via Firecrawl)
- W3C WCAG 2.2, 1.3.1 and 4.1.2: https://www.w3.org/TR/WCAG22/ (Verified: 2026-12-03)
