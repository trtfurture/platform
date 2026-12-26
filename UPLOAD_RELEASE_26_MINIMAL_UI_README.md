# Kenya Schools — Release 26 (original UI preserved)

This release is built from the original `platform-main.zip` project, not from the previous replacement-style UI package.

## Public UI changes are intentionally limited
- The existing site design, branding, homepage sections, images, advert placements, cards, school profile layout and existing pages are preserved.
- The top navigation is shorter to reduce crowding: Study & work abroad, My account, List your institution, Colleges, Universities, and More services.
- Explore, School map, Campus living, Local accommodation finder, Travel, Luxhari, School portals, Help, Invite & earn and Install app remain available under More services.
- Study & work abroad is placed first in Popular searches.
- Public school/institution totals are removed from county cards, directory result headers and map summaries/popups. Counts remain available in the administration area.
- The menu toggle is styled as a prominent blue button; the existing floating WhatsApp action remains available.

## Requested operating additions
- Global opportunity discovery, source checking and health reporting, duplicate detection, deadline monitoring, matching and account-dashboard recommendations.
- Administrator switches for study, employment and applicant plans; the pathways default to enabled and can be paused/enabled by the administrator. No CUE/NEA licence-reference gate is imposed.
- Expanded university and TVET directory seed records.
- Public institution suggestion form with duplicate checks and administrator review before publication.
- Institution source notes distinguish seeded directory records from institution-confirmed profiles.

## Deployment
- This is an additive code update. Keep the existing production database and uploads.
- Do not replace or reset the live SQLite database when deploying.
- The application has not been deployed to the live website. Test the admin actions and opportunity controls after deployment against a current database backup.
