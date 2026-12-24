# Kenya Schools — Release 13: Admin workspace, inbox and homepage refinement

This is a code-only upgrade for the existing `trtfurture/platform` repository (`main`). It builds on the existing Flask/SQLite application and the Release 12.4.1 Ad Studio.

## What changes

- Reorganises the admin navigation into business, community, growth and control priorities. Institution management is first; the inbox is a separate destination.
- Makes each admin section its own route (`/admin/institutions`, `/admin/marketplace`, `/admin/claims`, `/admin/portal-pricing`, `/admin/featured`, `/admin/reviews`, `/admin/archive`, `/admin/visitors`, `/admin/payments`, `/admin/referrals`, `/admin/settings`, `/admin/system`). The sidebar is compact and scrolls independently within the screen.
- Replaces the long inbox view with a WhatsApp-style two-pane inbox: conversation list on the left, selected chat on the right, internal scrolling, search, type filters and mobile back navigation.
- Adds unread tracking and an admin notifications endpoint. The admin workspace displays an unread badge and an on-site toast; if browser/PWA notifications are enabled, it also displays device notifications while the admin workspace is open.
- Allows the administrator to edit or delete only their own sent website replies. Changes are audited.
- Separates the public website message form from WhatsApp. Sending the website form no longer launches WhatsApp.
- Remembers the last private website conversation on that browser/device and offers **Continue previous chat** or **Start a new message** on the contact page.
- Compresses the homepage search controls, updates the heading to “KENYA'S BEST EDUCATION DISCOVERY PLATFORM”, groups VVIP, VIP and Regular placements together, removes the ad progress bar, and uses existing school photographs instead of the orbital SVG house-ad artwork where real photos are available.
- Makes Campus Living entry points open `https://trorinovationstech.co.ke` rather than the local empty listings page.

## Upload

1. Download and extract this patch.
2. Merge the contents into the root of the existing `trtfurture/platform` repository on `main`, preserving all folder paths.
3. Replace only the files supplied in the patch and add the new files.
4. Do **not** delete or replace `uploads/`, school-photo folders, other media, storage, or any existing database.
5. Commit and let the existing Render service deploy.

The ZIP contains code, templates, CSS, JavaScript and documentation only. It does not contain a SQLite database, uploaded school photographs, advertising media or user records. No image files are changed by this release.

## Notifications limitation

The in-site badge/toast updates while an authenticated admin page is open. Browser/PWA notifications require the administrator to click **Enable alerts** and grant notification permission. This release does not add a remote push service, so it cannot guarantee a notification while the browser/PWA is fully closed or the admin is signed out.

## Data migration

The migration is additive: it creates `admin_message_reads` and adds `edited_at` to `message_thread_replies` if missing. Existing conversations are seeded as already seen so historic messages do not all appear as new. No tables are rebuilt and no user messages are deleted by the migration. Do not upload or restore a database as part of this code deployment.

## Checks performed

- Python syntax compilation.
- JavaScript syntax checks for the main app, admin workspace and Ad Studio.
- Jinja parsing for all templates and a render smoke test of the new inbox template.
- SQLite schema/migration and inbox SQL smoke tests on an in-memory test database.
- Media inventory/hash comparison against the supplied project: no existing image/video path removed or modified.
- ZIP integrity check.

A full live Flask/Render integration test was not possible in this environment because the Flask runtime dependencies are not installed here. The code has not been deployed by this patch.
