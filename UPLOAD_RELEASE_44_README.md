# Kenya Schools — Release 44: Circular Screen 01 and Homepage Ad Placement

This is a patch-only update for the existing Flask project. Merge the included files into the repository root, keeping the directory structure. Do not replace the whole repository.

## What changes

- Removes the two institution-promotion panels from the homepage location below the school directory.
- Places Screen 03 and Screen 04 in that location, directly after the existing Campus Living / School Travel / School Uniforms / Property Finder service strip and immediately before the footer.
- Rebuilds Screen 01 as a true 1:1 circular placement. The outer frame, campaign scene, link, media and fallback are masked as a circle so older oval/ellipse rules cannot stretch it into an eye shape.
- Gives the Screen 01 frame a slow black / off-white / deep-red colour cycle. Advertiser-provided media and colours remain intact; the frame does not recolour a live campaign.
- Adds an editorial, randomly selected empty-state message set when Screen 01 has no active campaign. The empty state also transitions gently between dark, light and red treatments.
- Reduces the Earth graphic and positions it as a translucent atmospheric layer behind the hero search content.
- Gives Screen 01 its own homepage stylesheet, idle-state script, dedicated template partial, and matching circular Admin Ad Studio canvas styling.
- Corrects the Type reveal animation selector for published Screen 01 campaigns and the Admin preview.
- Preserves existing campaign records, media paths, dates, schedules, and screen assignment. No database migration is required.

## Files in this patch

- `templates/home.html`
- `templates/partials/ad-screen-one.html` (new)
- `templates/partials/head.html`
- `templates/partials/footer.html`
- `templates/partials/ad-campaign-playback.html`
- `templates/admin-ad-studio.html`
- `static/css/home-ad-layout.css` (new)
- `static/css/ad-screen-one-admin.css` (new)
- `static/js/ad-screen-one.js` (new)
- `static/js/ad-studio.js`

## Deploy

1. Take your normal application/database backup first.
2. Extract this ZIP and copy its included files into the same paths in your existing GitHub repository, replacing files with matching names.
3. Commit and push the changes so Render deploys the update.
4. After the deployment completes, hard-refresh the homepage and Admin Ad Studio with `Ctrl + F5`.
5. Check one active Screen 01 campaign, the empty state when no campaign is active, and Screens 03 and 04 beneath the service strip.

There are no new environment variables, dependencies, or database migrations in this patch. Existing ad content remains in the persistent database.

## Validation performed

- Python syntax check for `app.py` passed.
- Jinja parsing checks passed for all changed templates.
- JavaScript syntax checks passed for both ad scripts.
- CSS brace checks passed for both new stylesheets.
- Browser visual checks at desktop and mobile widths confirmed Screen 01 and its active campaign media are 1:1 circles, Screen 02 remains rectangular, and Screens 03/04 appear in the new lower position.
- Browser checks confirmed the Type reveal animation completes in the campaign preview and Admin canvas.

The Flask application was not run against the live Render database or deployment from this workspace. The live page should still be checked after deployment.
