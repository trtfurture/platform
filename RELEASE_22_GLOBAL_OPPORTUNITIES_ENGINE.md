# Release 22 — Global Opportunities engine and applicant accounts

Cumulative overlay: apply on top of Release 21. This patch preserves existing school, advert, photo, uploads and SQLite data. Database changes are additive only.

## Included
- Permanent applicant account IDs (`KS-GO-XXXXXXXX`), password login, private dashboard and sign-out.
- Security-question recovery with hashed answers and attempt lockout; an administrator can issue a one-time 24-hour recovery code after identity checks. Passwords are never viewable by administrators.
- Password recovery using a hashed security-question answer with attempt lockout; administrator can issue a one-time 24-hour recovery code after verifying the person's identity through a known contact. Passwords are never viewable by administrators.
- Basic / VIP / VVIP study-plan requests (1, 3 or all 11 countries), editable KSh prices, manual transaction-reference submission and admin payment confirmation. Defaults are KSh 600 / 1,500 / 2,500.
- Six-month default monitoring period and five guided-application credits per confirmed package. Each guided-application request consumes one credit; admin can refund a credit by declining a request. Applicants can request another package after using their credits or when monitoring expires.
- RSS/Atom feed ingestion from admin-configured public HTTPS feeds. Imported items are private drafts; no feed item is automatically published. URL checks block private/reserved IP destinations and redirects are revalidated.
- Rule-based country/pathway/qualification/field/funding match suggestions. They remain pending owner review until explicitly released.
- Dedicated admin workspace for applicants, providers, opportunities, feed sources, matches, guided-application requests, payments, applicant accounts, password recovery and engine runs.
- Approved providers can sign in and submit offer drafts; every offer still requires owner review. Provider subscription/listing fees are not included in this release and need a separately agreed tariff.
- Hourly background engine check while the Flask service is awake, a manual Run checks now control, and a token-protected POST endpoint for an external scheduler.

## Important operating boundaries
- Opportunity discovery is feed-driven, not a universal web crawler. The owner must configure trusted official RSS/Atom sources; feed results are drafts and require manual completion and verification.
- CUE student-recruitment and NEA overseas-employment authorization gates remain in force. Study plan charges and paid matching stay unavailable until study authorisation is properly in place. Employment applicant fees are not enabled; employer-funded recruitment only, subject to NEA rules.
- Feed sources must be added by the owner and should be official institutions, government bodies or recognised scholarship providers. Feed imports are drafts requiring manual verification.
- Matching is a relevance heuristic, not an admission/employment eligibility decision. The owner reviews every match.
- Email/SMS/WhatsApp automated sending is not configured; applicants see released matches and update notices in their private dashboard. Payment guidance links use the site contact settings; admin has contact shortcuts.
- Render free services can sleep. The hourly in-process engine runs only while the service is awake. For dependable scheduled checks, set a random `GLOBAL_ENGINE_CRON_TOKEN` (at least 32 characters) in the Render web service and configure a Render Cron Job or external scheduler to POST to `/internal/global-opportunities/engine` with `Authorization: Bearer YOUR_TOKEN`. Do not put the token in a URL or public source file. Alternatively use a persistent always-on worker.
- Applicant security questions are an additional recovery route, not strong identity proof. Prefer a private admin-issued recovery code after identity checks.

## Upload
Extract the ZIP into the existing GitHub project root and deploy once. Do not replace `schools.sqlite`, `uploads/`, `backups/`, or existing image/media folders. Back up the database before deploying any schema migration.
