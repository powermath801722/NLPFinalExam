# Netlify plans and credits (credit-based pricing, as documented on 2026-12-03)

**Owner:** Netlify (`netlify-engineer`) · **Verified:** 2026-12-03 against docs.netlify.com

## Which pricing model applies

"Starting on September 4, 2025, all new Netlify accounts will use the new credit-based pricing plans." Accounts created earlier on Free/Starter/Pro are now on **legacy** plans and may opt in to credits ([How credits work](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/)). We assume a new team account, so **credit-based Free**. If the team deploys from an older account, the legacy rules (build minutes, bandwidth quotas) apply instead and this note does not cover them.

## Monthly allotment

| Plan | Credits per month | When credits run out |
|---|---|---|
| Free | **300** | **Hard limit** |
| Personal | 1,000 | can buy more (auto recharge 500 credits for $5) |
| Pro | from 3,000 | can buy more (auto recharge 1,500 credits for $10); rollover if ≥ 5,000/month |

When the balance is used up, "all of your web projects (sites/apps) are paused" and visitors see a `Site not available` page. Monthly plan credits reset each billing cycle and normally do not roll over.

## What consumes credits

From the metered-billing table on the same page:

| Feature | Credits |
|---|---|
| Production deploy | **15 per successful deploy** ("build minutes no longer calculated") |
| Deploy Previews and branch deploys | **0** |
| Failed deploys; rolling back to an earlier production deploy | 0 |
| Bandwidth | **20 per GB** (web + database bandwidth) |
| Web requests | **2 per 10,000 requests** (page views, asset requests, function calls, redirects) |
| Compute (Functions, Preview servers, Agent Runners, Database) | 10 per GB-hour |
| AI inference (Agent Runners, AI Gateway) | 180 per USD of model usage |
| Forms submissions | free |

Edge Functions do not add compute; they are measured through web requests.

## Build minutes

"Build minutes are not calculated as their own metric in our Credit-based pricing plans." Concurrent builds remain a paid add-on ($40 per extra concurrent build on Personal and Pro) ([Billing FAQ for credit-based plans](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/billing-faq-for-credit-based-plans/)). A long build therefore costs time and queueing, not credits, but the build timeout (15 minutes according to a 2024 staff forum post) is still **UNVERIFIED** in current docs.

Related: "Why did it fail?" diagnoses on a failed deploy are free; "Fix with agent" starts an Agent Runner and uses credits ([Build troubleshooting tips](https://docs.netlify.com/build/configure-builds/troubleshooting-tips/)).

## EDUINTEL budget (ESTIMATE)

Assumptions: Free plan, Pyodide loaded from jsDelivr (not Netlify bandwidth), corpus JSON ~1.5–3 MB compressed for a full exploration session, ~0.3–0.5 MB for a quick visit.

| Item | Monthly usage (assumed) | Credits |
|---|---|---|
| Production deploys | 8 (about 2 per week, reviewed merges only) | 120 |
| Deploy Previews | unlimited | 0 |
| Bandwidth | 1,000 sessions × ~1.5 MB ≈ 1.5 GB | ~30 |
| Web requests | 1,000 sessions × ~40 requests = 40,000 | ~8 |
| Functions/compute | none | 0 |
| **Total** | | **~158 of 300** |

What would break the budget:

- **Self-hosting Pyodide.** About 7.5 MiB per cold visitor (measured, `docs/netlify-architecture.md` §2.5) is about 0.15 credits per cold visit; 1,000 cold visits ≈ 150 credits. Keep it on jsDelivr.
- **Deploying on every push to the production branch.** 20 production deploys use the whole 300 credits before anyone visits.
- **Un-sharded JSON.** If every visit downloads all record details (~4–6 MB uncompressed), bandwidth grows several times.

## How this applies to EDUINTEL

- Treat the production branch as protected: work on feature branches, review on Deploy Previews (free), and merge in batches. Consider a `[build] ignore` command that skips builds when only `docs/`, `reports/` or `knowledge/` changed (Netlify already skips builds when nothing in the base directory changed, but our base directory is the repo root). Whether a locked or unpublished production build still consumes 15 credits is not stated in the docs we read (UNVERIFIED), so do not rely on "stop auto publishing" to save credits.
- Keep the Explorer index small and lazy-load record shards (see `knowledge/software-architect/static-data-architecture.md`) because bandwidth is the main variable cost.
- Check usage under Team > Usage & billing weekly during the project; if credits reach about 200 in a month, freeze production deploys until the next cycle.
- If the team account is legacy (created before 2025-09-04), re-verify limits on the legacy billing pages before quoting any number in reports.

## Sources

- How credits work: https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/ (Verified: 2026-12-03)
- Billing FAQ for credit-based plans (build minutes, concurrent builds): https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/billing-faq-for-credit-based-plans/ (Verified: 2026-12-03)
- Build troubleshooting tips ("Why did it fail?" vs "Fix with agent"): https://docs.netlify.com/build/configure-builds/troubleshooting-tips/ (Verified: 2026-12-03)
- Deploy Previews: https://docs.netlify.com/deploy/deploy-types/deploy-previews/ (Verified: 2026-12-03)
- Measured Pyodide transfer size: `docs/netlify-architecture.md` §2.5 (project measurement, 2026-12-03)
