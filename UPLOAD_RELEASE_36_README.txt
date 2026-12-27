KENYA SCHOOLS — RELEASE 36 SITE, ADMIN AND AD STUDIO REPAIR

UPLOAD
1. Extract this ZIP at the root of the existing GitHub repository.
2. Keep the included platform-main/ folder structure. It replaces only the listed files in the deployed project.
3. Commit and push the changes, then allow Render to deploy.

IMPORTANT
- The deployed Flask application is platform-main/app.py (the Procfile runs gunicorn app:app from that project folder).
- This patch intentionally does not include or replace any database, uploads, storage folder, .env file, or Render environment variables.
- Do not copy these files into the older nested platform-main/platform-main/ duplicate folder.
- Existing campaign records and uploaded assets are retained. Only the known first-party sample campaigns are paused; no campaign rows or media files are deleted.

WHAT CHANGED
- Fixed the sitemap handler so all school/locality SQL reads finish before its SQLite connection closes. /sitemap.xml is canonical; /site.xml is now a compatible alias.
- Moved Screens 01 and 02 directly below the homepage hero and before the school photo showcase. Screens 03 and 04 remain lower on the page.
- Screen 01 is a premium oval. Empty placements remain blank until a real campaign is published; public adverts no longer display generic filler copy or invented calls to action.
- Refined Ad Studio previews and editing. Blank scenes stay blank; text-only and QR-only scenes are allowed; media can be cleared with the Clear selected control or Backspace/Delete after selecting the object on the canvas.
- Promoted frequent admin destinations to the top navigation. The sidebar now concentrates on operational tools and grouped secondary settings.
- Updated asset version strings so browsers fetch the new CSS and JavaScript.

AFTER DEPLOYMENT
- Open https://kenyanschools.co.ke/sitemap.xml and confirm it displays XML beginning with <?xml and a <urlset> element.
- /site.xml should return the same sitemap XML.
- Open the homepage and confirm the blank oval sits immediately below the hero.
- Open /admin/ad-studio, select Screen 01, add a scene, select an object on the canvas and test Backspace/Delete. Test clearing media, then save.

VALIDATION PERFORMED BEFORE PACKAGING
- Python compilation passed.
- JavaScript syntax checks passed for app.js and ad-studio.js.
- Jinja syntax parse passed for all 65 templates.
- Sitemap query-shape and XML parsing smoke tests passed using a temporary SQLite test database.
- Full Flask runtime / live Render verification was not possible in this environment because Flask is not installed here. Confirm the live routes after deployment.
