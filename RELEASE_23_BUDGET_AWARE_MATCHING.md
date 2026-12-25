# Release 23 — Budget-aware matching

Cumulative patch built on Release 22. It keeps additive-only SQLite migrations and does not include production data, uploads, school images, adverts or backups.

## Changes
- Applicants can provide a comfortable budget and a maximum budget, in KSh, with the period (per year, per semester or full programme). Existing records remain valid; old budget fields are retained.
- Administrators and approved providers can state estimated costs, their period, confirmed funding and whether funding is only potential/unconfirmed.
- Only confirmed funding is deducted from estimated cost. Unconfirmed scholarships are shown as possible, never treated as awarded.
- Matching classifies opportunities as within budget, stretch, over budget, cost unknown, budget unspecified or period mismatch.
- Over-budget opportunities can still reach the owner review queue when their other match signals are strong, but cannot be released to the applicant unless the owner explicitly confirms the applicant wishes to consider the over-budget option.
- Employment matching does not compare salary against study budgets.

## Important
Costs and funding are only as reliable as the information entered by the owner/provider. Annual, semester and full-programme estimates are not compared against one another. The service must not display an estimate as a confirmed tuition quote.

## Upload
Use this cumulative ZIP as one overlay over your existing project. Preserve the existing SQLite database, uploads, media, school photos, adverts and backup folders. Back up the database before deployment.
