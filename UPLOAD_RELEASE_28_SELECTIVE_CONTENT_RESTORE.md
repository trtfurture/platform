# Kenya Schools — Release 28 Selective Content Restore

## Where to restore

After deploying these changed files to the existing Render service, sign in to the admin and open:

**Settings & system → Selective content restore**

Direct route: `/admin/selective-restore`

## Upload order

1. Upload the changed-files ZIP to the existing GitHub repository, preserving the `platform-main/` folder paths.
2. Let the existing Render service deploy. Do not replace the live SQLite database.
3. Open **Admin → Settings & system → Selective content restore**.
4. Upload `kenyanschools-content-only-20261226.sqlite` from this release.
5. Review the preview, select the categories and click **Restore selected content safely**. A server-side safety copy is created first.
6. Review the Website inbox and Advertising studio.

## Included in the prepared content-only SQLite file

- School enquiries: 3
- Portal enquiries: 1
- Website contact messages: 1
- Saved email/WhatsApp reply records: 3
- Conversation thread replies: 4
- Ad campaigns: 4
- Ad scenes: 12
- Ad edit-history records: 6
- Ad clicks: 64
- Ad impressions: 205
- Basic business setting keys: 9

The file deliberately contains **no `schools` table**. It includes a minimal `ks_source_school_map` (source school ID, slug and name) only so old enquiries can reconnect to an institution already present in the live directory. The map does not create or update institution records.

## Explicitly protected

The selective importer never imports or updates schools, universities, colleges, campuses, institution photographs, directory records, products, accommodation/property listings, orders, payment records, customer accounts, pricing, global opportunity records, administrator/system settings, navigation, homepage content, application code or visual design.

Messages and ads are merged additively. Existing matching rows are detected so uploading the same source again does not create duplicates. Replies are remapped to their new/matched parent message IDs; ad scenes, versions and analytics are remapped to their new/matched campaign IDs.

Basic business details default to **Fill missing details only**. An explicit second option replaces only these nine keys: business name, contact email, contact phone, WhatsApp, M-PESA paybill, M-PESA till, M-PESA account/reference instructions, payment instructions and public address. No other settings are eligible.

## Media limitation

SQLite stores advertisement media paths, not uploaded image/video bytes. The restore page checks whether `/uploads/...` files are present on the current persistent uploads directory and warns if any are missing. If custom media is missing, recover those original files separately from an uploads archive. Text, scenes, transitions, animation and layout settings can still be restored.

## Safety / verification

- Upload accepts SQLite `.sqlite` / `.db` files only (maximum 120 MB).
- SQLite integrity is checked before preview and again before import.
- Each import takes a server-side safety backup first.
- Repeated imports are idempotent in local tests.
- Validation used the supplied December 26 backup and a separate test copy: messages and advertisements restored, while deliberately changed school data, global authorization controls, portal prices and a non-empty live business name were preserved in fill-missing mode.
- Python compilation and Jinja template parsing passed.
- Full live Flask route testing remains to be performed in the deployed Render environment because Flask is not installed in the build container.

The old full database replacement route remains available for exceptional whole-database recovery and is now labelled as dangerous. Do not use it for ordinary content recovery.
