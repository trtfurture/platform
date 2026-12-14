# Kenyanschools.co.ke SEO/map patch

Extract this archive over the root of the existing Flask/GitHub project, preserving the folder structure. It contains only files changed or added for this SEO and map upgrade.

## Before deployment

1. Back up the live SQLite database and uploads.
2. Replace the files in this patch at their matching paths in the existing repository.
3. Keep Render running the Python service (`gunicorn app:app --workers 1 --threads 8 --timeout 120`). The Node `server.js` is not the service configured in `render.yaml`.
4. Confirm Render has `CANONICAL_SITE_URL=https://kenyanschools.co.ke`, `ADMIN_USERNAME` and `ADMIN_PASSWORD`.
5. Deploy and verify `/robots.txt`, `/sitemap.xml`, `/map`, `/schools`, a county page and an institution profile.
6. Submit `/sitemap.xml` in Google Search Console and inspect the key URLs.

The database migration adds nullable latitude/longitude columns without replacing existing school data. Do not upload a new/empty SQLite database as part of this patch.

## Files included

- `app.py`
- `render.yaml`
- `templates/admin-dashboard.html`
- `templates/advertise.html`
- `templates/directory.html`
- `templates/home.html`
- `templates/map.html` (new)
- `templates/partials/head.html`
- `templates/partials/header.html`
- `templates/partials/school-card.html`
- `templates/school.html`
- `SEO_KEYWORD_MAP.md`
- `SEO_IMPLEMENTATION_NOTES.md`
- `DEPLOYMENT_CHECKLIST.md`
