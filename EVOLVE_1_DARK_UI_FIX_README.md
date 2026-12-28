# Kenya Schools — EVOLVE 1 Dark UI Fix 2

This is a focused visual correction for the Evolve 1 homepage.

## What was wrong
The Evolve 1 dark stylesheet existed at `static/css/evolve-1.css`, but the shared document head did not load it. The browser therefore continued to render the default white navigation and light homepage surfaces.

## What this patch changes
- Loads `evolve-1.css` on the homepage only, after the main site stylesheet.
- Uses a new cache-busting version so browsers fetch the corrected stylesheet.
- Applies the dark navigation background to the mobile dropdown as well as desktop navigation.
- Changes school cards, text-only school cards, card metadata, and their buttons to dark surfaces within the homepage dark zone.
- Preserves the existing homepage template and all page content.

## Apply
Extract this ZIP into the repository root, preserving folder paths, then deploy the updated commit.

Included files:
- `templates/partials/head.html`
- `static/css/evolve-1.css`

No app code, homepage content, database, school records, uploads, backups, or other project files are changed.
