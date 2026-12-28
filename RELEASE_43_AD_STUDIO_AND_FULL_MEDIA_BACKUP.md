# Kenya Schools Release 43 — Ad Studio & Full Media Backup

This is a patch for the existing Flask/GitHub project. Merge these files into the repository; do not replace the Render persistent disk or the live `storage` directory.

## Included fixes

- **Screen 01 geometry:** overrides the legacy oval shell on the public rotator itself, plus the inner scene and media, to make the published placement square.
- **Screens 03 and 04:** restores explicit visibility and responsive layout for both secondary public ad placements.
- **Complete ZIP backup:** adds an admin download containing the full SQLite database and every file in `uploads/`, including advert images and videos. Ad creative, text, scene order, effects, QR destinations and analytics are stored in the database.
- **ZIP restore:** accepts the new full archive and restores the archived database, campaigns and included uploads. Existing SQLite and legacy JSON restore behaviour remains available; those formats do not include all media.
- **Working creative controls:** adds independent heading, body and CTA text colours that save to the scene and appear in the public playback.
- **Modern effects:** adds a typewriter reveal and a black/white/red cinema colour-cycle preset. The editor preview and published ad use matching effects.
- **Requested copy:** legacy scenes named “Global Opportunities”, “Study Abroad”, “Your Next Chapter” and “About Us” are switched to typewriter only when they still use the old default fade-up effect. New scenes default to typewriter; deliberate animation choices are preserved.
- Cache versions are bumped so browsers load the new CSS and editor script.

## Files to merge

- `app.py`
- `templates/admin-dashboard.html`
- `templates/admin-ad-studio.html`
- `templates/partials/ad-campaign-editor.html`
- `templates/partials/ad-campaign-playback.html`
- `templates/partials/head.html`
- `static/css/site.css`
- `static/css/ad-studio.css`
- `static/js/ad-studio.js`

## Deployment and backup

1. Before deployment, download the existing SQLite/JSON backup as a precaution.
2. Merge the files above into the existing repository, commit and deploy.
3. Open Admin → Dashboard and use **Full backup · database + all media**. Keep the downloaded ZIP somewhere safe.
4. To restore that archive later, use the full database restore form and select the `.zip` file. A ZIP restore replaces the database with the archived database and restores the media contained in the archive.
5. After deployment, hard-refresh the public homepage and Ad Studio (`Ctrl + F5`).

Do not upload or replace `/var/data`, `storage`, or the Render disk contents when deploying this code patch.

## Validation

Python syntax, JavaScript syntax, Jinja template parsing, CSS brace balance and the expanded scene INSERT/UPDATE SQL statements passed static checks in the build workspace. A full Flask runtime test was not possible in this workspace because Flask is not installed here; the production app still needs its normal Render deployment check.
