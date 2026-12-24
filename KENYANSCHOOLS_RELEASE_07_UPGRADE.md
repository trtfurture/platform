# Kenya Schools — release 07 upgrade

This release upgrades the uploaded Flask project in place. It is an additive application update; it does not include or replace a production SQLite database, user uploads, campus photographs, backups, environment variables or credentials.

## What changed

### Two in-page advertising screens

- The homepage now has two separate, side-by-side advertising screens immediately below the main search hero. On phones they stack vertically, with no fixed edge rails or duplicate mobile strip.
- The former search-guide cards, location-discovery strip and real-campus-photographs intro block have been removed from this position and replaced by the two ad screens.
- Each screen has an independent queue. Existing `left` and `right` advert records retain their slot, title, message, destination, active state, order and schedule.
- Each advert can use one image (JPG, PNG, WebP up to 8 MB) or one video (MP4/WebM up to 40 MB). Video playback is muted, inline and looped. Uploading new media only changes the selected advert.
- Ad Studio shows impressions, clicks and edit counts. Each record can be edited, reordered, moved between screens, scheduled, paused or removed. The most recent edit snapshots include the previous and new title, position and destination.
- Existing ads and their media paths are not automatically deleted, migrated, re-ordered or replaced by the code change.

### Ecosystem links

- The sitewide Campus Living navigation link now opens `https://trorinovationstech.co.ke`.
- The separate Kenya Schools accommodation listings remain at `/campus-living`.
- School trip bookings open `https://travel.trorinovationstech.co.ke`.
- School uniforms open `https://luxhari.co.ke`.
- The links are in a compact homepage service strip, a small navigation dropdown, the footer, and the school-profile sidebar rather than expanding the main navigation into a long row.

### Phone installation and caching

- The install prompt and iOS Add to Home Screen guidance were already in the project and are retained.
- The service-worker cache version is bumped so browsers fetch the updated interface.
- Public uploaded images may now be cached for repeat/offline use. Videos, private uploads, admin pages, conversations and portal tracking pages are not cached.
- The explicit Save school offline action remains available for public school profiles.

### Contacts and conversations

- School profiles retain published institution phone, WhatsApp, email/Gmail and official website links.
- School profiles now include a private website enquiry form. It creates a private visitor-to-Kenya-Schools support conversation using the existing message-access link and admin inbox.
- Existing admin replies remain saved in the website conversation; choosing email or WhatsApp opens a pre-filled external draft. These external messages are not automatically sent by the server.
- Existing admin archive, restore and permanent-delete controls for conversations are retained.
- **Peer-to-peer public user chat is not included.** The supplied project has customer contact records but no verified customer sign-in, identity/consent layer, block/report controls or user-to-user moderation system. Adding an unrestricted public chat room would expose users to spam and impersonation. A proper next phase needs verified accounts and message moderation.

### School portals

- The sample website link remains on the request page and is now repeated beside the request builder.
- The live quote calculator now displays the initial deposit and the balance after deposit plus first-year hosting.
- If the production database has no existing portal price settings, first-run defaults are inserted: Essential Website KES 25,000; School Portal KES 55,000; Advanced Portal KES 95,000; annual hosting/maintenance KES 9,000; feature prices as shown in Admin → Portal pricing; initial deposit 50% of one-time development.
- These defaults are editable starter estimates, not a signed quotation. Review them in Admin → Portal pricing and set the business's actual costs before promoting them publicly. Existing portal price settings are not overwritten.
- The private tracking view now shows the approval stage, deposit amount and whether payment is confirmed. Admin workflow is: review/approve scope → request initial deposit → verify amount and payment reference in Admin → Payments → begin design/development. Development stages are blocked until a portal deposit is recorded as paid.
- Payment confirmation is manual. No M-PESA, card or bank payment gateway has been connected by this release.

### Preserved features

- Saved schools and compare-up-to-three remain browser/device-based.
- School profile contacts and local accommodation listings remain available.
- Existing inbox threads, replies, admin restore/purge and payment ledger remain.
- Existing uploaded campus photographs and existing advert media are not bundled or replaced by this source archive.

## Deployment notes

1. Back up the GitHub repository and download current SQLite and JSON backups from Admin before deploying.
2. Review the current GitHub branch for work newer than the uploaded source snapshot; merge rather than blindly overwriting newer work.
3. Apply this release to the existing repository. Do not upload a local database, `.env`, secrets or `/var/data` contents.
4. The supplied `render.yaml` uses `gunicorn app:app`. Keep the existing Render persistent disk mounted at `/var/data`; all uploaded advert media and the SQLite database use the configured storage directory.
5. After deploy, `/healthz` should report `ks-2026-12-24-release-07`.
6. Check the homepage at desktop, tablet and phone widths; open `/admin#advertising` to test both screens, video upload, schedules, pause, order, impression/click counts and edit history; and check `/school-portal`, `/portal-demo`, `/campus-living`, and a school profile.

The editing environment used for this archive did not have Flask installed, so an end-to-end Flask test-client run could not be completed here. Python syntax compilation, Jinja template parsing, JavaScript syntax checks and SQLite schema creation checks passed. Render's dependency install and live smoke tests remain necessary after deployment.
