# Static publishing: atomic deploys, the publish directory and file limits

**Owner:** Netlify (`netlify-engineer`) · **Verified:** 2026-12-03 against docs.netlify.com

## Only the publish directory ships

"Only files in the publish directory are deployed. Files and assets located outside of the publish directory won't be included in site deploys" ([Build configuration overview](https://docs.netlify.com/build/configure-builds/overview/#definitions)). For EDUINTEL the publish directory is `site/`. Everything else in the repository (`data/raw/`, `nlp/`, `pipeline/`, `tests/`, `reports/`) stays on the build VM and is discarded.

This is also our main **secret-hygiene control**: anything that must never be public (API keys, raw annotation notes, unpublished benchmark gold labels if we choose to keep them private) must never be written under `site/`.

`_headers` and `_redirects` files must end up **inside the publish directory** to take effect ([Custom headers](https://docs.netlify.com/manage/routing/headers/), [Redirects overview](https://docs.netlify.com/manage/routing/redirects/overview/)). If we use `netlify.toml` rules instead, they live at the repository root.

## Atomic deploys

From the [Deploy overview](https://docs.netlify.com/deploy/deploy-overview/#how-atomic-deploys-work):

- Each deploy is a **new, complete version**; Netlify compares it with the current deploy and uploads only changed files.
- "No changes go live on your site's public URL before all changes have been uploaded"; then the new version goes live on the CDN at once.
- The site is therefore never half-updated (unlike FTP/S3 file-by-file uploads, where new HTML can go live before its assets).
- Every new deploy invalidates the CDN cache for that deploy context ([Caching overview, Automatic invalidation](https://docs.netlify.com/build/caching/caching-overview/#automatic-invalidation-with-atomic-deploys)).
- Rolling back to an earlier production deploy is a first-class operation, and does not consume credits ([How credits work](https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/)).

### The one atomicity trap: open tabs and renamed files

The SPA guidance warns that with code splitting or hashed filenames, "filename changes may break asset references" across deploys and cause `Uncaught SyntaxError: Unexpected token` ([JavaScript SPAs](https://docs.netlify.com/build/configure-builds/javascript-spas/)). A tab opened before a deploy may request a file that no longer exists in the new deploy. Netlify's skew protection exists, but it is documented only for Astro and Next.js ([Deploy overview, Skew protection](https://docs.netlify.com/deploy/deploy-overview/#skew-protection)), not for a vanilla site.

For us this applies to versioned data paths (for example `site/data/v2026-12-01/records-003.json`): if the snapshot version changes, an old tab's lazy fetch can 404. The front end must treat a 404 on a data shard as "the site was updated" and offer a reload, rather than showing a broken page.

## File limits

| Limit | Value | Source |
|---|---|---|
| Files per deploy | no limit | [Deploy overview](https://docs.netlify.com/deploy/deploy-overview/) |
| Files per directory | **54,000**; any directory in the publish dir above that makes the deploy fail | same |
| Large single files | "Files over 10 MB in size are not well-supported by our CDN and may fail to upload", which can fail the entire deploy | [Build troubleshooting tips, Large files or sites](https://docs.netlify.com/build/configure-builds/troubleshooting-tips/#large-files-or-sites) |
| Many HTML files | tens of thousands of HTML files can make processing take many minutes (does not fail) | same |
| Redirect rule volume | if the serialized `_redirects` + `netlify.toml` rules are too large, the deploy might fail (no number given) | [Redirects overview](https://docs.netlify.com/manage/routing/redirects/overview/) |

## Deploy types

- **Production deploy**: from the production branch; served at the primary domain; **15 credits** each on credit-based plans.
- **Deploy Preview**: built from a pull/merge request; **0 credits**. Netlify adds `X-Robots-Tag: noindex` to Deploy Previews ([Deploy Previews](https://docs.netlify.com/deploy/deploy-types/deploy-previews/)).
- **Branch deploy**: any other branch, if enabled; **0 credits**.

Deploy logs exist for every deploy. Failed and cancelled deploys are cleaned up automatically after a retention period. **Re-checked 2026-12-04:** the [Manage deploys](https://docs.netlify.com/deploy/manage-deploys/manage-deploys-overview/) page says 30 days (90 on paid plans), and the [Deploy overview](https://docs.netlify.com/deploy/deploy-overview/) page still says "6 months old". The two pages conflict, so do not rely on old failed logs remaining available.

### Deleting and superseded deploys (checked 2026-12-04, Manage deploys page)

- **Automatic deletion:** all deploys are deleted after 30 days on the Free plan (90 on paid plans). Netlify never auto-deletes the published deploy, the most recent successful production deploy, or the most recent successful branch deploy per branch. Enterprise may change the period.
- **Manual deletion:** a Developer or Team Owner can delete a deploy in the UI. The published deploy and in-progress deploys cannot be deleted. After deletion the permalink returns a generic 404, and the deploy log goes with it.
- **Rollback republishes:** "Publish Deploy" republishes an older successful deploy instantly. Auto publishing then overwrites it on the next Git production deploy.
- **Locking** stops auto publishing. It does not remove content.
- **Permalinks:** "The web content at this URL never changes" (Deploy overview). Whether a superseded permalink stays public before deletion is **[UNVERIFIED]** as a direct statement. The retention rules imply it does.
- **Password protection** covers "your project's deploys". The Protect deploys page does not say whether it applies to old or production deploys ([Protect deploys](https://docs.netlify.com/deploy/protect-deploys/), last updated 2026-07-28 per the page, read 2026-12-04).

The EDUINTEL takedown runbook is in `docs/deploy.md` §10.

## How this applies to EDUINTEL

- `publish = "site"`. `pipeline/export/` writes only into `site/data/`, `site/nltk_data/` and `site/data/entity_patterns.json`; source code, `data/raw/` and `data/annotations/` are never copied there.
- Budget: no single file near 10 MB. Keep each JSON shard under about 1 MB uncompressed (see `knowledge/software-architect/static-data-architecture.md`), and never ship the full 4.3 MB multi-language `punkt_tab.zip` (use the English-only repack, about 103 KB).
- Per-record files: 2,500–3,500 records is far below 54,000 per directory, but sharded files (for example 100 records per shard) mean fewer requests and faster deploy diffs.
- Add a build-time assertion in `pipeline/build.py`: count files per directory under `site/` and fail above 10,000 (a safety margin), and fail on any file above 5 MB.
- Use Deploy Previews for every pull request. Merge to the production branch only when the preview is reviewed, because each production deploy costs 15 of the Free plan's 300 monthly credits.

## Sources

- Build configuration overview: https://docs.netlify.com/build/configure-builds/overview/ (Verified: 2026-12-03)
- Deploy overview (atomic deploys, 54,000 files, skew protection, deploy log): https://docs.netlify.com/deploy/deploy-overview/ (Verified: 2026-12-03)
- Build troubleshooting tips (large files): https://docs.netlify.com/build/configure-builds/troubleshooting-tips/ (Verified: 2026-12-03)
- JavaScript SPAs: https://docs.netlify.com/build/configure-builds/javascript-spas/ (Verified: 2026-12-03)
- Caching overview: https://docs.netlify.com/build/caching/caching-overview/ (Verified: 2026-12-03)
- Deploy Previews: https://docs.netlify.com/deploy/deploy-types/deploy-previews/ (Verified: 2026-12-03)
- Manage deploys: https://docs.netlify.com/deploy/manage-deploys/manage-deploys-overview/ (Verified: 2026-12-03)
- How credits work: https://docs.netlify.com/manage/accounts-and-billing/billing/billing-for-credit-based-plans/how-credits-work/ (Verified: 2026-12-03)
