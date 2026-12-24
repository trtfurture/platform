# Kenya Schools Release 12.1 — startup, ads and storage hotfix

This is the corrected upload package for Release 12. It includes the inbox improvements, selectable inbox themes, TV-style first-party campaigns for all three ad screens, and the startup fix from the Render log.

## Corrected issues

1. **Startup exception fixed.** `migrate_schema()` runs during module import, before the general `now()` helper is defined. The three house campaign inserts now use a timestamp created inside the migration, so the `NameError: name 'now' is not defined` no longer occurs.
2. **Starter ad image URLs fixed.** The Flask app uses `static_url_path=''`, so ad images use `/images/ads/...` (not `/static/images/ads/...`).
3. **Cache version bumped.** Browser and service-worker cache keys are Release 12.1 so visitors do not keep stale Release 12 assets. The nine small SVG campaign scenes are also precached.
4. **Production storage guard added.** The app refuses to silently use temporary project-local storage when `/var/data` is unavailable. This prevents the live SQLite DB, uploads, backups and session key from being silently displaced on a redeploy.
5. **Website inbox replies remain inline.** A website-only reply saves into the same conversation and redirects back to the matching inbox section. Email and WhatsApp remain optional prepared drafts; selecting either is what opens the external-draft page.

## Database safety

The uploaded SQLite backup `schools-20261224T110132Z.sqlite` passed `PRAGMA integrity_check`. The Release 12.1 migration was tested on a copy: it preserved all 208 school rows, 3 enquiries, 1 contact message, 2 portal requests, 4 conversation-thread replies, 3 external reply records, 5 reviews and 690 visitor events. It added exactly 3 house campaigns and 9 scenes. Running the migration twice did not duplicate the campaigns. The original uploaded SQLite file was not modified.

The SQLite database does not itself contain the uploaded-media directory. Do not delete, replace or detach an existing persistent disk or `uploads` folder. The app's restore route applies the migration to a staged SQLite backup before swapping it into place.

## Required Render storage configuration

The checked-in `render.yaml` already declares a 1 GB persistent disk named `schools-data` mounted at `/var/data`. Your Render log explicitly says that the running service did not have `/var/data` mounted/writable. If the service is not managed by the Blueprint or has not applied that disk declaration, open the existing `schoolskenya` web service in Render and attach a persistent disk at `/var/data` before deploying this patch. Do not create a second service. The next startup should log: `SCHOOLS storage: using Render persistent disk at /var/data.`

If attaching a new empty disk, restore the uploaded current SQLite backup only if the live database is not already on the disk. Back up any newer data first. Do not place the SQLite file in the GitHub repository. Use the Admin → Backup & Restore screen when a restore is actually needed.

## Upload / deploy

1. In Render, confirm the existing service has its persistent disk mounted at `/var/data`.
2. Back up the live database and uploads.
3. Apply the patch ZIP to the existing GitHub repository root, preserving folder paths; commit and push to `main`.
4. Wait for Render to finish, then verify `/healthz` reports `ks-2026-12-24-release-12-1-inbox-house-ads-hotfix`.
5. Verify the images `/images/ads/screen01-01.svg`, `/images/ads/screen02-01.svg`, `/images/ads/screen03-01.svg` load and confirm all three screens in Admin → Ad Studio.

Do not upload the full-project snapshot over the repository if you already have later changes. Prefer the targeted patch. Do not replace the production database, uploads, Render environment variables or persistent disk as part of the code deployment.
