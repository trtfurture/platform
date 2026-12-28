# Kenya Schools — Evolve 1 homepage correction

This is a selective template correction for the homepage `TemplateNotFound` error.

## Files
- `templates/partials/ad-screen-three-default.html` — restores Screen 03's USA study default creative.
- `templates/partials/ad-screen-four-default.html` — supplies the UK study/work default creative used by the same homepage template.

Both templates are self-contained, require no database changes, and retain the homepage's existing campaign logic: a published Screen 03/04 campaign is still shown when present; the default creative is shown only when that screen has no active campaign.

## Apply
Extract this ZIP into the repository root, preserving the `templates/partials/` folder path. Deploy the resulting commit. Do not delete or replace the database, uploads, backups, or other project files.
