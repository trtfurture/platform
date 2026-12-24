# KenyaSchools Release 12.3 — Visual Ad Studio

This is a code-only update built on the Release 12.2 startup-fix code and Release 12.1 project baseline.

## Ad Studio improvements
- Reworked the scene editor into a visual creative workspace.
- Image and video upload supports click-to-browse and drag-and-drop onto each scene.
- Immediate local preview after selecting media; validates supported media type and size in the browser.
- Drag-and-drop scene ordering, while retaining the existing move-up/down controls.
- Per-scene font family, text animation, composition/layout, text alignment, and text colour controls.
- Creative settings are saved in additive SQLite columns with safe defaults for existing scenes.
- Public playback applies the selected typography, composition, alignment, colour and animation.
- Cache version and release identifier updated.

## Upload
Merge the files in this patch into the existing GitHub repository, preserving all other files. Do not replace the SQLite database, uploads folder, or any existing media. The patch does not contain a database.

The upload editor accepts JPG/PNG/WebP images up to 8 MB and MP4/WebM videos up to 30 MB per scene. The app request ceiling remains 120 MB. Uploaded media is stored in the configured application uploads directory; ensure Render persistent storage is configured before uploading production media.

## Validation performed
- Python syntax compilation passed.
- JavaScript syntax checks passed for app.js and service-worker.js.
- SQLite schema migration test on a copy of the supplied backup passed; creative columns were added and a test creative insert succeeded; integrity check returned `ok`.
- No database file is included in this patch.
- No full Flask runtime or live Render deployment test was performed in this environment.
