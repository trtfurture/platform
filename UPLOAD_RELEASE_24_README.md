# Release 24 — Restore Study & Work Abroad hub and improve discoverability

This is a small overlay patch for the existing Kenya Schools project.

## What this patch changes
- Restores the missing `templates/opportunities-abroad.html` page. The existing `/opportunities-abroad` route was trying to render that missing template, which caused the generic error page on click.
- Adds the destination guide, pathway links, reviewed-listing state, applicant guidance, partner-review link and clear service limitations. It also preserves the existing Basic / VIP / VVIP plan preview, showing prices only when the study plans are authorised and activated.
- Improves the hub's title, search description, canonical/structured metadata and FAQ structured data.
- Adds explicit AI-readable site-guide discovery through the `/llms.txt` alternate link and updates the AI-readable text with the destination and service details.
- Makes the homepage call-to-action clearer: “Explore study & work abroad”.
- Updates the section stylesheet cache version and release identifier.

## Files in this patch
- `app.py`
- `templates/opportunities-abroad.html` (new)
- `templates/home.html`
- `templates/partials/head.html`
- `static/css/global-opportunities.css`
- `static/llms.txt`

## Apply
1. Back up the existing GitHub project before replacing files.
2. Extract this ZIP into the same project directory that contains `app.py`, allowing the listed paths to overwrite their matching files and add the new template.
3. Commit and deploy the existing project as usual.
4. After deployment, open `/opportunities-abroad` and confirm the hub loads; then test the destination cards, listings, study, scholarship, overseas-work and partner links.

This patch does not include or modify the production SQLite database, uploaded files, school photographs, adverts, videos, backups or other media. Do not replace those assets when applying this overlay.

## Validation
- Python syntax compilation passed.
- All 54 Jinja templates parsed successfully.
- The new hub template rendered with representative data and the destination loops and empty-listing state passed.
- A full Flask HTTP test could not be run in this editing environment because Flask is not installed here; validate the live route after deployment.
