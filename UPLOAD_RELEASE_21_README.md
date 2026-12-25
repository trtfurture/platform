# Kenya Schools — Release 21 upload notes

This is a **code-only overlay patch** for the existing KenyaSchools.co.ke Flask project. It is not a replacement project.

## Apply

1. Keep a fresh copy of your GitHub project and its current SQLite backup.
2. Extract this ZIP into the root of the existing project, preserving the folder paths, and allow the listed code files to be replaced.
3. Commit and deploy through your normal GitHub → Render workflow.
4. Check `/opportunities-abroad`, `/admin/global-opportunities`, `/partner/login` and `/llms.txt` after deployment.
5. In Admin → Settings, confirm the site's official support email and WhatsApp number. The new support links use those existing settings; no personal number is hardcoded.

## Data safety

The ZIP contains no SQLite database, storage folder, uploads, school photographs, advert media, backups, `.env` file or credentials. The new database tables are created additively on startup. Do not delete or replace the production SQLite database or `uploads/` directory when deploying.

## Important release scope

- Applicant interest forms and a private review queue are included.
- Provider verification requests create a password-protected account, but sign-in remains locked until the owner approves the organisation.
- Approved providers can submit opportunity drafts; only the owner can verify and publish them.
- Study and overseas-employment publication controls default to OFF. Entering a reference is not legal verification; confirm the licence or licensed partnership before enabling a regulated service.
- Displayed Basic / VIP / VVIP prices are **proposed previews**, not an active checkout. No payment gateway, payment collection, payment ledger, automated periodic opportunity search, matching scheduler or automated applicant notifications are included in this release.
- Overseas job seekers are not charged a generic job-unlock or placement fee by this release.

The 24-hour review and hours-to-months search wording describes service targets / possible timelines, not guaranteed response or placement times.
