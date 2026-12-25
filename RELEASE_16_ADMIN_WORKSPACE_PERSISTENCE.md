# Kenya Schools — Release 16: Persistent Admin Workspace

This is an incremental, code-only patch for the existing `trtfurture/platform` repository (`main`). Apply it **on top of Release 15**. It corrects the admin interface inconsistency without changing school data, advertising records, uploads or photos.

## What was fixed

- The redesigned workspace stylesheet now loads on the bare `/admin` overview route as well as `/admin/<section>` routes. Previously, the condition matched `/admin/...` but accidentally excluded `/admin` itself.
- The shared Release 13/14 admin top bar and sidebar are now actually used by the dashboard section pages. The old duplicate navigation markup has been removed from that dashboard template.
- The inbox now uses the same shared top bar, sidebar, active navigation states and overall workspace layout. Its WhatsApp-style two-pane conversation view, filters, search, reply, archive and mobile back behavior remain in place.
- The shared top bar's alerts button now uses the notification hook already implemented by `admin-workspace.js`. A dangling reference to a missing `admin-notifications.js` file was removed.
- The inbox badge and sidebar badge are updated by the same live unread-count handler.
- Asset query versions and the service-worker cache version were advanced so browsers do not continue using the previous admin CSS/JS after deployment.
- The Ad Studio keeps its dedicated canvas/editor workspace; its existing admin functions remain unchanged.

## Apply the patch

1. Download and extract `KenyaSchools-release-16-persistent-admin-workspace-code-patch.zip`.
2. Merge the contents into the root of the same GitHub repository, preserving folder paths. This patch assumes Release 15 is already present.
3. Commit and push to the existing deployment branch, then let Render deploy.
4. After deployment, reload `/admin` and the admin sections. The new asset URLs and service-worker version will force the new workspace styles to load; if a browser tab remains open, do a hard refresh once.

## Preservation

- No SQLite database, database migration, user records or school records are included.
- No `uploads/` folder, school photographs, advertising media or other image binaries are included.
- No admin route handlers or form actions were changed. Existing management, review, payment, advertising, owner, backup, restore and messaging actions remain connected to their current endpoints.

## Checks performed

- Python syntax compilation of `app.py` passed.
- Jinja parsing passed for the changed admin templates and shared partials.
- Inbox and dashboard templates rendered with test context; their HTML tag nesting was checked.
- JavaScript syntax checks passed for `admin-workspace.js`, `app.js` and `service-worker.js`.
- The bare `/admin` stylesheet condition and inbox content visibility rule were verified.
- ZIP integrity and code-only contents were checked.

The patch has not been deployed to Render, and live browser verification against the production service has not been performed.
