# EDUINTEL research-doc template

Copy, rename to `docs/<kebab-case-topic>.md`, fill every section, and add the file to `docs/README.md`.

```markdown
# <Title>

## 1. Research question

<One or two sentences: the decision or question this document answers for EDUINTEL.>

## 2. Detailed findings

| Finding | Status | Source |
|---|---|---|
| <fact> | [VERIFIED] | [<page>](<url>) |
| <number, n, environment> | [MEASURED] | `<script path>` |

<Short prose where a table is not enough. Quotes under ~25 words, in quotation marks.>

## 3. Technical implications

1. <What this means for nlp/, pipeline/, site/, netlify.toml, data/ ...>

## 4. Implementation recommendations

* <Concrete: path, command, pin, JSON shape.> [RECOMMENDATION]

## 5. Limitations and uncertainties

* [UNVERIFIED] <what could not be confirmed and why>
* <methodological limits specific to this topic>

## 6. Sources (verified YYYY-MM-DD)

* [<Title>](<url>) — <what it supports>. Verified: YYYY-MM-DD

## 7. Verified facts vs. recommendations

| Statement | Status |
|---|---|
| <...> | Verified (<source>) |
| <...> | Recommendation |
```

## Knowledge-note variant (`knowledge/<agent-id>/<topic>.md`)

```markdown
# <Topic>

**Scope:** <what this note covers>   **Verified:** YYYY-MM-DD

## Key facts
- <fact> — [source](<url>)

## Details
<...>

## Sources
- [<Title>](<url>). Verified: YYYY-MM-DD

## How this applies to EDUINTEL
- <file, decision or risk this affects>
```
