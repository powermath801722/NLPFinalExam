# Architecture Decision Records (Michael Nygard's format)

> **Superseded in part by ADR-0001 (2026-12-04):** EDUINTEL uses flat, un-hashed paths (`site/data/<name>.json`, `site/nltk_data/<package>.zip`) with Netlify's default revalidating cache. Any versioned path (`data/v/...`, `nltk_data/v1/...`) or `immutable` caching described below is research context, not the build plan. See `docs/adr/0001-static-data-layout.md`.

**Owner:** Architect (`software-architect`) · **Verified:** 2026-12-03 against the original post on cognitect.com (via Firecrawl)

## Source and idea

Michael Nygard proposed ADRs in "Documenting Architecture Decisions" (Cognitect blog, 15 November 2011; the post is dedicated to the public domain under CC0) ([cognitect.com](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)). The post is itself written as an ADR. Its argument, paraphrased:

- Architecture decisions on agile projects are made over time, not all up front.
- Large documents are never kept up to date and nobody reads them; small, modular documents "have at least a chance at being updated".
- The hardest thing to recover later is *why* a decision was made. Without the rationale, a newcomer can only **blindly accept** or **blindly change** it, and both are risky.

His decision: keep a collection of records for "architecturally significant" decisions, meaning those that "affect the structure, non-functional characteristics, dependencies, interfaces, or construction techniques".

## The format (five parts)

| Part | Nygard's guidance (paraphrased, short quotes) |
|---|---|
| **Title** | A short noun phrase, e.g. "ADR 9: LDAP for Multitenant Integration". |
| **Context** | The forces at play (technological, political, social, project-local), which are probably in tension. The language is "value-neutral", describing facts. |
| **Decision** | Our response to those forces, "stated in full sentences, with active voice. 'We will …'" |
| **Status** | "proposed" until stakeholders agree, then "accepted"; later "deprecated" or "superseded" with a reference to the replacement. |
| **Consequences** | The resulting context after the decision. List all of them, "not just the 'positive' ones". |

Further rules from the post:

- One ADR = one significant decision. Each should be one or two pages, written "as if it is a conversation with a future developer", in full sentences (bullets only for visual style).
- Store them in the repository (he used `doc/arch/adr-NNN.md`) in a lightweight markup such as Markdown.
- Number them sequentially and monotonically; **never reuse numbers**.
- A reversed decision is kept and marked superseded: it is still relevant that it *was* the decision.
- The consequences of one ADR often become the context of later ones.

## EDUINTEL template

```markdown
# ADR-0003: Precompute all spaCy output at build time; no runtime NLP server

Status: Accepted (2026-12-03)
Supersedes: —   Superseded by: —

## Context
EDUINTEL must use NLTK and spaCy and must deploy on Netlify with no external
application server. Netlify runs Python only during the build; Functions are
TypeScript/JavaScript/Go and Edge Functions are Deno with 50 ms CPU per request
(docs.netlify.com, verified 2026-12-03). Pyodide 314.0.8 ships NLTK 3.9.4 but not
spaCy. Users also want to analyse their own abstracts.

## Decision
We will run every spaCy analysis of the corpus in `python -m pipeline.build` and
publish the results as versioned static JSON in `site/data/`. For user text we will
run NLTK in Pyodide in a module Web Worker and apply the exported EntityRuler
patterns with a JS matcher labelled "spaCy patterns applied in-browser by a JS
matcher — not the spaCy model".

## Consequences
- Positive: no runtime compute or Functions credits; reproducible outputs per commit.
- Negative: user text gets no spaCy NER, dependencies or noun chunks; the UI must say so.
- Neutral: build time grows with corpus size; we must keep it within Netlify's build limit.
- Follow-ups: ADR on JSON sharding; ADR on CSP for Pyodide.
```

## Decisions that already deserve ADRs

Drawn from `docs/technical-recommendations.md` and the fixed architecture:

1. Python only at build time; static publish dir `site/` (accepted).
2. Data acquisition outside the build; dated snapshot committed to `data/raw/` (accepted).
3. spaCy for the corpus, Pyodide NLTK + JS pattern matcher for user text (accepted; example above).
4. Vanilla JS + SVG, no framework or npm build step (accepted).
5. Pin `nltk==3.9.4` to match Pyodide 314.0.8 (accepted).
6. Pyodide from jsDelivr rather than self-hosted (accepted; bandwidth credits).
7. Versioned, content-hashed JSON with immutable caching (proposed).
8. JSON Schema 2020-12 validation in the build (proposed).
9. Hash-based routing (proposed; removes the need for redirects).
10. CSP with `'wasm-unsafe-eval'` and a jsDelivr allowlist (proposed; pending a Playwright test).

## How this applies to EDUINTEL

- Store ADRs as `docs/adr/ADR-NNNN-short-title.md` (our `docs/` folder plays the role of Nygard's `doc/arch/`). Keep an index table in `docs/adr/README.md`.
- An ADR is required before anyone adds a runtime component (Function, Edge Function, server), a new third-party origin, a new NLP library, or changes a JSON contract's major version.
- Each ADR cites its evidence with links and a verification date, following the project's honesty rules; unverified facts are labelled UNVERIFIED in the Context section.
- Reviews: the architect accepts ADRs; the orchestrator links them in handoffs so that later agents read the rationale instead of re-litigating decisions.

## Sources

- Michael Nygard, "Documenting Architecture Decisions", Cognitect blog, 2011-11-15: https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions (Verified: 2026-12-03 via Firecrawl)
- Project decisions: `docs/technical-recommendations.md` §3, §4, §7
