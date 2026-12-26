# Release 30 — Institution Discovery Desk

## What it adds
- New zero-result action: search administrator-approved discovery sources for the visitor's missing institution.
- Candidate records are stored separately from the live `schools` table.
- Admin page at `/admin/institution-discovery` to add HTTPS source URLs, run refreshes, review candidates and export approved candidate rows.
- Duplicate checks before a candidate is inserted into the directory. Approved candidates are created as `pending` and `unverified`; they are not publicly published automatically.
- CSV export and a generated Python data file for review and later GitHub seeding.
- Daily refresh script at `scripts/refresh_institution_sources.py`.

## Important operating rules
1. Only add sources you are authorised to access. Prefer official public registers, regulator pages, and institution-owned websites.
2. The crawler checks `robots.txt`, rejects non-HTTPS and private-network destinations, limits response size/time and spaces requests. If robots.txt cannot be read, the source is skipped.
3. This is not an unrestricted internet crawler and does not copy competitor databases wholesale. Do not bypass logins, CAPTCHAs, paywalls, technical restrictions or rate limits. Respect source terms, copyright, database rights and personal-data rules.
4. Search-time discovery checks only the configured approved sources. If no approved sources have been configured, it will report no credible match and direct the visitor to Suggest an Institution.
5. Set up a Render Cron Job to run once daily with command `python scripts/refresh_institution_sources.py`. The normal web service does not run an always-on background scheduler. The visitor's explicit search can also trigger a limited source check.
6. A discovered candidate is a lead, not verified fact. Review the source and duplicate status. The approval action creates a pending, unverified school record; an administrator must complete the existing profile review before publication.
7. Admin CSV and Python exports contain only approved discovery candidates. Review generated data before committing it to GitHub; do not auto-commit unverified external content.

## Database safety
The two discovery tables are additive. Existing school rows, photos, advertisements, orders, accounts, payments and site settings are not rewritten by this feature. Existing institution suggestions continue to work independently.

## Deployment
Upload the changed-files ZIP into the existing project root, preserving folders. No database backup restore is needed. The app's normal additive schema migration creates the two new discovery tables.
