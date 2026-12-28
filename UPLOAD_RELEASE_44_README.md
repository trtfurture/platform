# Kenya Schools — Release 44: Circular Screen 01 and Homepage Ad Layout

This is a **selective patch**, not a replacement of the Kenya Schools project. The ZIP contains only the files listed below. Extract or copy them into the root of the existing repository, preserving their paths. Files not included in this patch should remain untouched.

## What this update does

- Restores the missing `templates/partials/ad-screen-one.html` partial. The uploaded homepage already included this partial, but the file was absent from the archive; that missing include could cause the homepage to fail while rendering.
- Makes public Screen 01 a true circular placement. The outer display, campaign scene and clickable media are clipped to a circle, with an approximately 300 px desktop display and a smaller responsive mobile size.
- Adds a calm black / off-white / deep-red frame cycle. When there is no active Screen 01 campaign, the circular screen shows a restrained idle design with rotating editorial messages. The idle script only targets the empty state; it does not modify published campaign content.
- Adds a separate homepage stylesheet and a small standalone idle-message script. Existing ad records, campaign schedules, media paths and the shared campaign-playback renderer are preserved.
- Makes the Admin Ad Studio Screen 01 preview circular and updates its visible labels to say “Circular screen”. Screen 02–04 retain their existing shapes and editing flow.
- Reduces and softens the Earth graphic in the homepage hero, placing it behind the search content with a blue atmospheric overlay.
- Updates the application release marker to `ks-2026-12-28-release-44-circular-screen-one`.

## Homepage layout already present in the uploaded project

The supplied `templates/home.html` already had the two requested promotional panels removed. It also already had the correct lower-page order: Campus Living, School Travel, School Uniforms and Property Finder, followed by Screen 03 and Screen 04, then the footer. I inspected and preserved that template instead of replacing an already-correct section or including an unchanged file in the patch.

## Files included

- `APP_RELEASE`
- `app.py`
- `templates/admin-ad-studio.html`
- `templates/partials/head.html`
- `templates/partials/footer.html`
- `templates/partials/ad-screen-one.html` **(new)**
- `static/css/home-ad-layout.css` **(new)**
- `static/css/ad-screen-one-admin.css` **(new)**
- `static/js/ad-screen-one.js` **(new)**
- `static/js/ad-studio.js`
- `UPLOAD_RELEASE_44_README.md`

No database file, product/school records, uploads, environment files, backups, nested legacy app copy, or other project directories are included.

## Apply the patch

1. Make your normal backup of the repository and database.
2. Extract this ZIP into the root of the existing GitHub repository. Allow the included files to replace files at the same paths; do not delete or replace other project files.
3. Review the changed-file list, then commit and push the update so your existing deployment pipeline can deploy it.
4. After deployment, hard-refresh the public homepage and `/admin/ad-studio`.
5. Check Screen 01 with an active campaign and with no active campaign. Also select Screen 01 in the Ad Studio, save a test campaign only when ready, and confirm Screen 02–04 remain unchanged. Check that Screens 03 and 04 remain below the four service links and directly above the footer.

No database migration, new environment variable, or new package dependency is introduced by this patch.

## Checks performed in this workspace

- `python -m py_compile app.py` passed.
- Jinja syntax parsing passed for all 66 templates, and all literal template include/import targets resolved.
- `node --check` passed for `static/js/ad-screen-one.js` and `static/js/ad-studio.js`.
- Both new CSS files parsed without stylesheet syntax errors.
- The homepage source was checked for the four requested service links, the Screen 03 / Screen 04 order, their placement before the footer, and the absence of the two removed promotional messages.
- The active ad loader was inspected and already returns all four screen placements; no ad database or rendering-query changes were needed.

**Runtime limitation:** Flask is not installed in this workspace, and dependency installation was unavailable, so I could not start the full Flask application or run an integration test against the live database/Render service. A full visual browser run was also not completed here. The static/template/syntax checks above passed, but please perform the post-deployment checks in step 5 before treating the live release as verified.
