---
name: frontend-accessibility
description: Build and review EDUINTEL's vanilla-JS static interface to WCAG 2.2 AA intent - semantic HTML landmarks, labelled filters and controls, full keyboard operation, visible and unobscured focus, 4.5:1 text and 3:1 non-text contrast, 24x24 px targets, text alternatives and data tables for SVG charts, live-region status for the Pyodide analyser, and reduced-motion support. Use when writing or reviewing site/index.html, site/css, site/js components, chart containers, record cards, filters, or the "Analyze Your Own Research" page, or when planning accessibility tests.
---

# Front-end Accessibility

## Purpose

EDUINTEL is a public research tool. If a screen-reader or keyboard user cannot filter records, read a chart or run the analyser, the platform excludes the people it claims to inform. ACM principle 1.4 notes that failing to design for accessibility "may constitute unfair discrimination". The target is WCAG 2.2 Level AA **intent**; no formal conformance claim is made without an audit.

## When to use / when not to

Use it when:
- writing or reviewing any HTML, CSS or JS under `site/`;
- adding a chart, filter, tab, dialog, tooltip or badge;
- building the analyser page (long-running Pyodide work with progress and results);
- writing browser tests in `tests/browser/`.

Do not use it for:
- choosing chart forms and encodings (see `data-visualization`; this skill covers how charts are exposed accessibly);
- privacy headers (see `privacy-by-design`).

## Procedure

1. **Semantic structure first.** One `<h1>` per page, ordered headings, landmarks (`<header>`, `<nav>`, `<main>`, `<footer>`), a "Skip to main content" link, `lang="en"` on `<html>`, unique `<title>` per view. Use native elements (`<button>`, `<a href>`, `<select>`, `<input type="checkbox">`, `<details>`) before ARIA.
2. **Label every control.** Each filter (dimension, design, year range, population, source) has a visible `<label>` or a `<fieldset>` + `<legend>`. Icon-only buttons have an accessible name. Badges such as "low confidence" or "exploratory" are text, not colour or icon alone.
3. **Keyboard.** Every action works with Tab/Shift-Tab, Enter and Space. Focus order follows reading order. No keyboard traps (check dialogs and the worker-progress state). Custom widgets (tabs, comboboxes) follow the WAI-ARIA Authoring Practices patterns.
4. **Focus.** Keep a visible focus indicator (do not remove `outline` without a replacement); the focused element must not be hidden behind the sticky header or the "research map" banner (2.4.11 Focus Not Obscured (Minimum), new in 2.2).
5. **Contrast and colour.** Text ≥ 4.5:1 (large text ≥ 3:1), UI components and chart marks ≥ 3:1 against adjacent colours (1.4.3, 1.4.11). Never encode meaning by colour alone: confidence uses filled vs outline badges plus text; gap cells show the count as text.
6. **Targets** at least 24×24 CSS px or adequately spaced (2.5.8 Target Size (Minimum), new in 2.2). Small chart marks get a larger invisible hit area or a keyboard-reachable list equivalent.
7. **Charts.** Each SVG chart sits in a `<figure>` with a `<figcaption>` stating what it shows, n and the caveat ("Descriptive counts from abstracts. Not a quality or certainty rating."). Give the SVG `role="img"` and an `aria-labelledby` pointing to a title and a short summary, and provide a "Show data table" toggle with a real `<table>` (`<caption>`, `<th scope>`). Interactive marks must also be reachable via that table or a list of links.
8. **Dynamic content.** Filter results announce their new count in a polite live region ("312 records match"). The analyser announces "Loading Python (about 7.5 MB, first visit only)…", progress and completion via `role="status"`; errors use `role="alert"` and suggest a fix. Disable "Analyze" while busy with `aria-disabled` and explain why.
9. **Motion and zoom.** Respect `prefers-reduced-motion` (no animated transitions of charts). Layout works at 320 CSS px width and 200% text zoom without loss of content (reflow 1.4.10). Use relative units.
10. **Test.** Automated: axe-core in Playwright over every page (zero serious/critical issues), keyboard-only navigation script, mobile viewport. Manual: one screen-reader pass (NVDA or VoiceOver) through the Explorer, a chart and the analyser per release. Record results in `reports/`.

## EDUINTEL conventions

- No front-end framework; components are plain ES modules in `site/js/`. Charts are hand-built SVG.
- Every chart's underlying rows come from `site/data/*.json`, so the data table is generated from the same JSON as the SVG, never typed separately.
- Fixed captions are part of the accessible name or description: "N records mention X", "Co-occurrence means mentioned together, not that one affects the other", "Potential gaps in this corpus, requiring human verification".
- The analyser input has a visible label, character guidance, and the privacy notice ("Your text is processed in your browser and never leaves this device") programmatically associated via `aria-describedby`.
- Abstract excerpts use `<blockquote>` / `<q>` with a citation link, so quoted author text is distinguishable from EDUINTEL labels for screen readers too.

## Quality checklist

- [ ] Landmarks, single h1, skip link, page titles.
- [ ] All controls labelled; no colour-only meaning.
- [ ] Full keyboard path through filters, record cards, charts (via table) and analyser.
- [ ] Focus visible and not obscured by sticky elements.
- [ ] Contrast measured (text 4.5:1, non-text 3:1), including dark mode if offered.
- [ ] Each chart has figcaption, text summary and data table.
- [ ] Live regions for result counts and analyser status.
- [ ] Reduced motion respected; reflow at 320 px.
- [ ] axe-core run clean in CI; manual screen-reader pass logged.

## Common pitfalls

- `<div onclick>` instead of `<button>`.
- Tooltips that appear only on hover and hold the only copy of a number or caveat.
- SVG with `aria-hidden="true"` and no alternative.
- Placeholder text used as the label.
- A blocking spinner during the Pyodide cold load with no status text.
- Heatmaps whose only signal is colour intensity.

## Who holds this skill

- ★ Expert: **Interface** (`frontend-engineer`).
- ○ Working: **Visual** (`visualization-expert`), **Quality** (`qa-engineer`).

## References

- `docs/ethics-and-responsible-research.md` R15 (accessibility requirement), ACM 1.4
- `docs/technical-recommendations.md` §4.1 (vanilla JS + SVG), §5 (Pyodide load on slow links)
- `docs/netlify-architecture.md` (Pyodide cold-load measurements)
- `knowledge/frontend-engineer/`, `knowledge/visualization-expert/`, `knowledge/qa-engineer/`
- WCAG 2.2 (W3C Recommendation): https://www.w3.org/TR/WCAG22/ (new AA criteria 2.4.11 Focus Not Obscured (Minimum) and 2.5.8 Target Size (Minimum); verified 2026-12-03)
- How to Meet WCAG 2.2 (Quick Reference): https://www.w3.org/WAI/WCAG22/quickref/
- WAI-ARIA Authoring Practices Guide: https://www.w3.org/WAI/ARIA/apg/
- axe-core for Playwright: https://playwright.dev/docs/accessibility-testing
