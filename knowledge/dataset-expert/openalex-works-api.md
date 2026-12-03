# OpenAlex `/works` endpoint: filters, search, `select`, paging

Verified: 2026-12-03 (docs read through Firecrawl; two live API calls made without a key)

## Endpoint and response shape

- List endpoint: `https://api.openalex.org/works`. Single work: `/works/{id}` or `/works/doi:{doi}`.
- A list response has a `meta` block and a `results` array. `meta.count` is the total number of matches. `meta` also reports the cost of the call (`cost_usd`) and, for every query, the query it actually ran, written in OpenAlex's query language at `meta.x_query.oql`.
- Single-entity GETs are free. List and search calls draw on a daily budget (see `openalex-access-pricing-and-limits.md`).

## Filters (`filter=`)

From the Filter page (last updated 1 Dec 2026):

- Syntax: `filter=attribute:value,attribute2:value2`. Filters are case-insensitive.
- **AND:** separate filters with commas. For AND on one attribute, repeat it or use `+` (for example `institutions.country_code:fr+gb`). `+` does not work for search filters or yes/no filters.
- **OR:** use `|` inside a single filter (`type:article|review`). You can join up to **100 values**. OR works only *within* a filter; OR between different filters is an error.
- **NOT:** prefix the value with `!` (`type:!paratext`).
- **Ranges:** `>` and `<` for numbers (`cited_by_count:>9`). There are also convenience filters such as `from_publication_date:2015-01-01` and `to_publication_date:2026-12-31`.
- **Values with commas or spaces** need double quotes. Search filters are the exception.
- The live list of filter keys is at `https://api.openalex.org/properties/works`. The page listed 201 keys for works, including `has_abstract`, `language`, `type`, `is_retracted`, `is_pulled`, `primary_topic.id`, `primary_topic.subfield.id`, `topics.id`, `study_designs.id` and `title_and_abstract.search`.
- **Sync filters cost money.** `from_updated_date`, `from_created_date`, `to_updated_date` and `to_created_date` need a Member+ or Partner plan and otherwise return `403 "Plan upgrade required"`. Do not use them.

## Search

From the Search page (last updated 1 Dec 2026):

- `search=` on works matches title, abstract, full text (for works with `has_fulltext:true`) and keywords. Scoped parameters are `search.title`, `search.title_and_abstract` and `search.title_abstract_keywords`. Each has an `.exact` (unstemmed) form, and each can appear once per request; several are combined with AND.
- **Boolean operators** are `AND`, `OR` and `NOT` in upper case. Words side by side are an AND group. Without parentheses, NOT binds tightest, then AND, then OR. A minus sign does **not** exclude a word.
- **Quoted phrases** match exactly. In title and abstract searches, stop words count inside a short quoted phrase. Proximity uses `"a b"~N`. Wildcards (`*`, `?`) need `search.exact` and at least 3 characters before the wildcard.
- **Stemming and stop-word removal** apply by default: "possums" also matches "possum".
- **Filter-form search is deprecated.** `filter=title.search:...` and `filter=title_and_abstract.search:...` still work, but the docs now recommend the `search` query parameters. Both forms cost the same ($1 per 1,000 calls).
- **URL length limit:** at most **8,190 bytes** for a GET. For longer Boolean queries, POST the query as OQL or split the OR list and take the union of the IDs.
- **Time limit:** a search gets **5 seconds**. If it runs out of time, `meta.timed_out` is `true` and the count and results are incomplete and can differ between runs.
- **Relevance ordering:** results are sorted by `relevance_score`, which includes a capped citation boost. `rerank=true` reorders the top 100 and doubles the cost. **Do not use rerank** for corpus building.

## `select=`

From the Select Fields page (last updated 28 Jul 2026):

- Returns only the listed fields, for example `select=id,doi,display_name`.
- **Root-level fields only.** `select=open_access` works; `select=open_access.is_oa` is an error.
- Works on list and single-entity endpoints, but not with `group_by` or autocomplete.

## Paging

From the Paging page (last updated 14 Oct 2026):

- `per_page` defaults to 25. The supported range is **1–100**. `per_page=200` is accepted as deprecated legacy behaviour; do not rely on it.
- **Basic paging:** `page × per_page` must not exceed **10,000**.
- **Cursor paging:** start with `cursor=*` and follow `meta.next_cursor` until it is `null` and `results` is empty. It **needs a free API key past the first page**. Without a key, `cursor=*` works but following `next_cursor` returns **401**.
- Do not cursor through the whole of `/works`. For bulk data, use the snapshot.

## Live checks (2026-12-03, no key)

**Call 1.**

```
https://api.openalex.org/works?search.title_and_abstract=%22intelligent%20tutoring%22&filter=primary_topic.subfield.id:3304,has_abstract:true,publication_year:2024,type:article&select=id,doi,display_name,abstract_inverted_index,is_retracted,primary_topic,topics,language&per-page=2
```

- `meta.count` = 225.
- `meta.per_page` = 2, so the hyphenated `per-page` spelling was accepted.
- `cost_usd` = 0.001 and the header `x-ratelimit-credits-used` = 10, i.e. billed as a search.
- `meta.x_query.url` shows the server rewrote the `search.title_and_abstract` parameter into a `title_and_abstract.search` filter.
- Results contained only the selected keys.

**Call 2.**

```
https://api.openalex.org/works?filter=primary_topic.id:T14414,is_retracted:true&select=id,is_retracted,is_pulled&per_page=1&cursor=*
```

- `meta.count` = 102, and `next_cursor` was returned without a key.
- The result had `is_retracted: true` and `is_pulled: true`.
- We did **not** follow the cursor (the docs say that returns 401 without a key).

Raw responses were kept in the session scratchpad only, not in the repo.

## How this applies to EDUINTEL

- `pipeline/acquisition/openalex.py` should:
  - use `search.title_and_abstract=` (not the deprecated filter form) plus `filter=` for subfield/topic, `has_abstract`, `language:en`, `type:article|review` and dates;
  - set `per_page=100`;
  - send an explicit `select=` listing the snapshot fields: `id,doi,title,abstract_inverted_index,publication_year,publication_date,language,type,primary_location,open_access,authorships,topics,primary_topic,keywords,study_designs,cited_by_count,is_retracted,updated_date`.
- **Our pull is about 5.5k–66k records**, so it goes past 10,000 results or needs a cursor. Use a free key held in `OPENALEX_API_KEY` (never committed) and cursor paging. Alternatively, keep each query under 10,000 results with basic paging.
- **Check `meta.timed_out` on every page and fail the pull if it is true.** Record `meta.count` and `meta.x_query.oql` in `data/metadata/manifest.json` so the query that actually ran is preserved.
- **Keep the Boolean query to 5 or fewer operators where possible.** Broader Boolean searches are limited to 1 request/s without a key and 2/s with a free key (see `openalex-access-pricing-and-limits.md`).

## Sources

- OpenAlex, Filter: https://help.openalex.org/api/filtering/ (Verified: 2026-12-03)
- OpenAlex, Search: https://help.openalex.org/api/searching/ (Verified: 2026-12-03)
- OpenAlex, Select fields: https://help.openalex.org/api/selecting-fields/ (Verified: 2026-12-03)
- OpenAlex, Paging: https://help.openalex.org/api/paging/ (Verified: 2026-12-03)
- Live API: https://api.openalex.org/works (Verified: 2026-12-03)
