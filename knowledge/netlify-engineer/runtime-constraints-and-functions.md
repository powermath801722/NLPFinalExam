# Runtime constraints: Functions, Edge Functions, Server, and why EDUINTEL uses none

**Owner:** Netlify (`netlify-engineer`) · **Verified:** 2026-12-03 against docs.netlify.com · **Re-checked:** 2026-12-04

**Re-check 2026-12-04.** The [Functions configuration](https://docs.netlify.com/build/functions/configuration/) page has only TypeScript, JavaScript and Go tabs, and no Python tab. Its default values are 1024 MB memory, a 60 s synchronous limit and a 15 min background limit, and the 1024–4096 MB range applies to credit-based Pro and Enterprise plans. The [Functions overview](https://docs.netlify.com/build/functions/overview/) (last updated 2026-11-10) does not list languages at all, so the Configuration page is the source that confirms the language list. The Get started tabs cited below were not re-fetched.

## The rule

On Netlify, **Python runs only at build time**. Everything a visitor requests is either a static file from the CDN or code written in JavaScript/TypeScript (or Go for Functions). Nothing on Netlify's side can run NLTK or spaCy at request time. The only runtime Python in EDUINTEL is Pyodide inside the visitor's browser.

## Netlify Functions (serverless)

What they are: "A function is a file in your project that contains server-side code for responding to an event." Netlify runs it "in an ephemeral runtime environment" and scales it with traffic; for web requests the function receives a `Request` and a `Context` and returns a `Response` ([Functions overview](https://docs.netlify.com/build/functions/overview/)).

Languages: the [Get started](https://docs.netlify.com/build/functions/get-started/) page has **TypeScript**, **JavaScript** and **Go** tabs; Go functions must use the "Lambda-compatible functions API". There is no Python option. Functions live in `netlify/functions/` by default.

Default limits ([Functions configuration](https://docs.netlify.com/build/functions/configuration/)):

| Limit | Default | Configurable? |
|---|---|---|
| Memory | 1024 MB | Yes, 1024–4096 MB, only on credit-based Pro and Enterprise plans |
| Synchronous execution | 60 seconds | No |
| Scheduled execution | 30 seconds | No |
| Background execution | 15 minutes | No |
| Buffered request/response payload | 6 MB (binary bodies are Base64-encoded, about 4.5 MB effective) | No |
| Streamed response payload | 20 MB | No |
| Background request/response payload | 256 KB | No |

Billing: on credit-based plans, Functions consume **compute** at 10 credits per GB-hour (memory × run time) and count as web requests ([How credits work](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/)).

```ts
// netlify/functions/hello.mts — the documented shape (shown only to illustrate;
// EDUINTEL has no functions directory)
export default async (req: Request) => new Response("Hello, world!");
```

## Edge Functions

TypeScript and JavaScript in "a secure runtime based on Deno", executed at the edge location nearest the user ([Edge Functions overview](https://docs.netlify.com/build/edge-functions/overview/)). Limits ([Edge Functions limits](https://docs.netlify.com/build/edge-functions/limits/)):

- Code size: 20 MB after compression.
- Memory per set of deployed edge functions: 512 MB.
- **CPU execution time per request: 50 ms** (waiting on I/O is not counted).
- Response header timeout: 40 s.
- Netlify custom headers (including basic-auth headers) **do not apply** to edge function responses; edge functions run before redirects; cached edge functions shadow static files.

A 50 ms CPU budget rules out booting a Python-in-WebAssembly runtime (our measured Pyodide cold start is seconds, `docs/netlify-architecture.md` §2.5).

## Netlify Server (Early Access)

A long-lived **Node.js** server (Express, Fastify, Hono, Koa, or a Functions-style handler). The docs mark it "in Early Access" with limited functionality ([Netlify Server](https://docs.netlify.com/build/server/)). It is JavaScript/TypeScript only, and it would be exactly the "application server" the project brief excludes.

## Why EDUINTEL uses no Functions at all

| Question | Answer |
|---|---|
| Could a Function run spaCy for user text? | No: no Python runtime. Re-implementing spaCy in JS would not be spaCy. |
| Could a Function proxy OpenAlex/ERIC at request time? | Technically yes, but the design fixes acquisition as a developer-run, committed snapshot so builds are reproducible and the site never calls external APIs. |
| Could a Function store user submissions? | It could, but privacy by design keeps pasted text in the browser; no server ever sees it. |
| Cost | Zero functions means zero compute credits and a smaller attack surface. |
| Headers | Our `_headers`/`[[headers]]` rules (CSP, caching) apply only to files served from Netlify's store, not to function output ([Custom headers, Limitations](https://docs.netlify.com/manage/routing/headers/#limitations)). Static-only keeps every response under one header policy. |

## How this applies to EDUINTEL

- Do not create `netlify/functions/` or `netlify/edge-functions/`; if a teammate proposes one, it needs an ADR that explains why the build or the browser cannot do the job.
- "Analyze Your Own Research" runs Pyodide 314.0.8 + nltk 3.9.4 in a module Web Worker in the browser. spaCy-derived features for user text are only the exported EntityRuler patterns applied by a JS matcher, labelled "spaCy patterns applied in-browser by a JS matcher — not the spaCy model".
- Everything else (NER, noun chunks, topics, similarity, trends, gaps, evaluation) is precomputed by `python -m pipeline.build` and published as JSON in `site/data/`.
- Re-check this note if Netlify announces a Python runtime; until then, any statement that "Netlify runs our NLP" must say "at build time".

## Sources

- Functions overview: https://docs.netlify.com/build/functions/overview/ (Verified: 2026-12-03)
- Get started with Functions: https://docs.netlify.com/build/functions/get-started/ (Verified: 2026-12-03)
- Functions configuration (default limits, memory): https://docs.netlify.com/build/functions/configuration/ (Verified: 2026-12-03)
- Edge Functions overview: https://docs.netlify.com/build/edge-functions/overview/ (Verified: 2026-12-03)
- Edge Functions limits: https://docs.netlify.com/build/edge-functions/limits/ (Verified: 2026-12-03)
- Netlify Server: https://docs.netlify.com/build/server/ (Verified: 2026-12-03)
- How credits work: https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/ (Verified: 2026-12-03)
- Custom headers: https://docs.netlify.com/manage/routing/headers/ (Verified: 2026-12-03)
