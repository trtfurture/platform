# Release 31 — Compact Abroad Hub & Live Institution Discovery

## Included
- Reworked the public Study & Work Abroad landing page into a shorter, action-led experience.
- Added a responsive, clickable destination locator linking to the existing country guide pages.
- Reduced repeated explanatory copy while retaining the essential application-safety note.
- Improved country-page titles and descriptions for Kenyan study-abroad search intent.
- Added an in-place status endpoint for institution discovery and browser polling on no-result school searches.
- Search results now match meaningful query terms instead of requiring the complete search phrase to appear in an institution name.
- Existing school records remain the primary directory; discovered candidates are shown as possible matches pending verification, not silently published as confirmed schools.

## Files changed
- `app.py`
- `templates/opportunities-abroad.html`
- `templates/directory.html`
- `templates/partials/head.html`
- `static/css/global-opportunities.css`
- `static/js/institution-discovery-live.js`

## Safety and data
- No SQLite database is included or replaced.
- No school, institution, account, review, message, advertising or opportunity records are modified by this release.
- The discovery crawler continues to use administrator-approved HTTPS sources and respects robots.txt.
- No competitor database is copied. Candidate records require review before publication.

## Checks
- Python syntax compilation passed.
- Jinja template parsing passed for modified templates.
- Full Flask integration test could not run in the build environment because Flask dependencies are not installed here; deploy-stage testing is still required.
