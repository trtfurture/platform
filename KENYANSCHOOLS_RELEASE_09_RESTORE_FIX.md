# Kenya Schools — Release 09 Restore and Admin Recovery Fix

## What caused the admin error

The uploaded SQLite file `schools-20261224T065139Z.sqlite` passes `PRAGMA integrity_check` and contains 208 schools. It is an older database snapshot that predates the later admin and advertising schema. In particular, it does not contain `site_ads` and lacks newer fields such as `enquiries.deleted_at`, `contact_messages.deleted_at`, and several portal/school fields.

Release 08's restore handler replaced the live database before it completed the upgrade, then ran only a partial migration list. The admin dashboard subsequently queried newer fields that were still missing, resulting in the generic HTTP 500 error page.

## What changed in Release 09

- The same complete `migrate_schema()` function now runs both at application startup and on a staged restore database.
- Uploaded backups are integrity-checked, migrated, and checked for the required tables/columns before the live database is touched.
- A pre-restore database copy is made before the atomic replacement. Failed swaps restore that safety copy.
- Database access is serialized during the swap. The filesystem-backed admin session directory and persistent session-signing key are not cleared or replaced.
- The restored database is reopened, switched back to WAL mode, and integrity-checked before the restore is reported as successful.
- JSON-backup media is decoded and validated before the database swap. A media-copy problem cannot undo a valid database restore.
- The admin System panel now lists server-side safety copies and, when recorded, highlights the exact copy made immediately before the last restore. Admins can download it and upload it through the restore form.

## Data checks performed against the uploaded SQLite file

- SQLite integrity: `ok`
- Schools: 208
- Enquiries: 3
- Portal enquiries: 2
- Contact messages: 1
- Institution reviews: 5
- Visitor events: 690
- All tested admin dashboard SQL queries succeeded after full migration.

The supplied SQLite file does not include the ad-management tables introduced in later releases. It is therefore not the best recovery point if the goal is to restore the advertising campaigns/settings that existed immediately before this upload. Use the server-side **Recovery copy from the last restore** highlighted in the System panel, if available, to return to that earlier state.

## Deployment

1. Keep the existing Render persistent disk attached at `/var/data`. Do not delete or reformat it.
2. Apply the two changed files from the Release 09 patch at the repository root: `app.py` and `templates/admin-dashboard.html`.
3. Commit and push the change so Render deploys Release 09.
4. On startup, Release 09 runs the complete schema migration against the current database already on the persistent disk. Do not upload the same older SQLite backup again just to fix the admin error.
5. Open `/admin/login`. Once signed in, go to **Backup, restore & system health**. Download the highlighted pre-restore recovery copy if you need the pre-upload advertising and admin data, then restore that copy through the standard restore form.
6. Check `/healthz`; the release field should read `ks-2026-12-24-release-09`.

## Preservation notes

This is a two-file application patch plus documentation. No existing image/media asset was changed or removed. No Render environment variable, administrator username/password, persistent disk, uploaded media folder, or session-signing key is changed by this patch. The patch does not deploy itself; it must be pushed to the existing repository and deployed by Render.
