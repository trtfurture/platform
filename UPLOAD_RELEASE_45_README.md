# Kenya Schools — Release 45: Screen 01 Restore & Blue Horizon UI

This is a selective patch for the existing Flask/GitHub project. Extract the ZIP into the repository root and preserve the included paths. It does not replace the project or its data.

## What this update fixes

- Restores the dedicated homepage ad-layout stylesheet that was already present in the project but was not linked by the shared page head. Screen 01 now receives its intended circular shell and remains visible in both the active-campaign and idle states.
- Loads the matching Screen 01 Admin Ad Studio preview stylesheet, so the editing canvas uses the same circular geometry as the public placement.
- Re-aligns the rotating Earth to the vertical centre of the Nairobi / University of Nairobi hero photograph on desktop and mobile, rather than letting it drift with the length of the search copy.
- Replaces the homepage's black navigation belt with translucent University-of-Nairobi-inspired blue glass, plus a fine moving premium-gold horizon divider. The mobile navigation uses the same blue finish.
- Refines homepage search controls, hover/focus feedback, school-card interactions and ad-contact links while keeping the established content and page structure.
- Bumps the public asset and service-worker cache versions so browsers request the corrected stylesheets.

## Data and compatibility

- No database schema, ad campaigns, campaign schedules, school records, uploaded media, user files, SEO metadata, environment variables or secrets are changed.
- Screen 02, Screen 03 and Screen 04 retain their existing rendering and management logic.
- No new package or dependency is required.

## Files included

- `APP_RELEASE`
- `templates/partials/head.html`
- `templates/partials/footer.html`
- `static/manifest.webmanifest`
- `static/css/evolve-1.css`
- `static/css/home-ad-layout.css`
- `static/css/ad-screen-one-admin.css` (included as the matching preview asset)
- `static/js/app.js`
- `static/service-worker.js`
- `UPLOAD_RELEASE_45_README.md`

## Upload

1. Keep a normal backup of the GitHub repository and Render database before deployment.
2. Extract this ZIP at the root of the existing GitHub repository. Allow the included files to replace files at the same paths; do not create another `platform-main/` folder.
3. Review the changed-file list, commit and push the changes, then let the existing Render deployment run.
4. Hard-refresh the homepage and `/admin/ad-studio`. On the public homepage, check Screen 01 with and without an active campaign. In Ad Studio, select Screen 01 and confirm its preview remains circular.
5. Confirm the Earth sits level with the centre of the Nairobi hero image, the blue/gold header is visible on desktop and mobile, and Screens 02–04 remain available.

## Validation

Static Python compilation, Jinja parsing, JavaScript syntax checks, CSS brace checks and selective-patch path checks were run in the build workspace. A full live Render/browser verification was not performed here.
