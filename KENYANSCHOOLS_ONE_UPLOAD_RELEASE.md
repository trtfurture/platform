# Kenya Schools — consolidated release ks-2026-12-24-release-04

This ZIP contains the complete source snapshot supplied for the Kenya Schools project, with the feature upgrade merged into it. It is intended to be applied **once** to the existing GitHub repository. It is based on the uploaded `platform-main.zip`; it is not a fresh copy fetched from GitHub.

## Important before replacing files

1. Back up the current GitHub repository and download a current SQLite/JSON backup from `/admin`.
2. Compare the current GitHub branch with this supplied snapshot. If newer changes were pushed after the uploaded snapshot, merge them rather than overwriting them blindly.
3. Extract the contents of this ZIP directly into the existing repository root and allow matching source files to be replaced. The archive has no extra enclosing project folder.
4. Commit and push once. Do not upload the SQLite database, `.env`, credentials, or Render persistent-disk contents.
5. Keep the existing persistent disk mounted at `/var/data`; the new code applies additive database migrations and does not include the live database.

## Render runtime — do not mix the two entry points

The supplied `render.yaml` declares the Python/Flask deployment. Its build command is `pip install -r requirements.txt` and its start command is `gunicorn app:app --workers 1 --threads 8 --timeout 120`. The repository also contains a legacy Node/Express entry point (`server.js` and `views/`); this release's new routes and updated screens are implemented in the Flask entry point (`app.py`, `templates/`, `static/`). The connected Render service must actually run `gunicorn app:app`. If the Render dashboard uses `npm start` / `node server.js`, this Flask upgrade will not be served.

## Verify the release before judging the design

After Render completes a successful deploy, open:

- `/healthz` — JSON must contain `"release": "ks-2026-12-24-release-04"`.
- `/school-portal` — must show **View sample portal**, the package/feature price calculator, and the detailed booking form.
- `/portal-demo` — must show the fictional sample school website.
- `/saved-schools` — saved school list.
- `/compare-schools` — school comparison page.
- `/admin#advertising` — **Ad Studio**, with left/right placement summaries, a create form, editable advert cards, pause/publish control and click counts.
- `/admin#portal-pricing` — configure all real KES prices before inviting customers to submit priced bookings.

If `/healthz` does not report this release ID, stop there: the wrong branch/service is being deployed, the latest commit was not built, or Render is using the other entry point. Do not keep uploading another patch until the release check matches.

## Included features

- Mobile-responsive public layouts, phone-friendly navigation and touch-sized controls.
- Installable PWA prompt, app manifest, versioned service-worker cache, offline fallback, and explicit offline saving for public school profiles.
- Saved schools and up-to-three-school comparison (stored locally on the visitor's device).
- Two sponsored placements, desktop side rails on wide screens and a compact sponsored strip on smaller screens/phones, with click counting.
- Sample school portal at `/portal-demo`.
- School portal quotation builder with server-side recalculation, stored quotation breakdown and private request tracking.
- Private portal progress tracking, client replies, and final portal link field for handover.
- Website conversation replies, plus email and WhatsApp draft hand-offs.
- Archive/restore/permanent-delete controls, with portal payment ledger history retained when a portal request is purged.
- Administrator-controlled featured school ordering with drag-and-drop and phone arrow controls.
- School profile claim requests and manual verification.
- Property Finder link from Campus Living to `https://trorinovationstech.co.ke`.
- Ad Studio for creating, editing, pausing, moving and deleting sponsored adverts.

## Configuration and limitations

- Configure actual portal package prices, annual hosting/maintenance and every add-on under Admin → Portal pricing. Blank prices remain unconfigured; use zero only when an item is intentionally free. The calculator currently prices the selected package and selected priced features. Free-text custom requirements are captured for review and may require a separate quotation; they are not automatically priced.
- Email and WhatsApp options save the reply to the website thread and open a pre-filled external composer. Server-side automatic delivery needs configured email and approved WhatsApp Business integrations. The admin currently chooses a delivery hand-off per reply; multi-channel automated dispatch is not included.
- Profile claims are manually reviewed; they do not create school self-service accounts. The delivered portal URL is recorded at handover; automatic creation of login credentials for the school's own portal is not included.
- Offline mode is for public pages/assets and explicitly saved public school profiles. Messages, bookings, payments, account pages and admin functions need internet. Private admin/customer content is not cached.
- Saved school lists live in the visitor's browser on that device and are not synced across devices.

## Existing data safety

Do not remove or replace Render's persistent disk, `/var/data/schools.sqlite`, `/var/data/uploads`, `/var/data/backups`, or the stored session key. The archive intentionally excludes production data and secrets.
