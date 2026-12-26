# Kenya Schools — Release 26

This is an additive update to the existing Flask application and database. Upload these project files to the existing GitHub repository; do not replace the persistent database.

## What changed

- Replaced study, employment and study-plan licence-reference gates with administrator on/off controls. All three controls default to enabled on an existing installation once; later changes persist.
- Added official-source discovery from RSS, Atom and public HTTPS opportunity pages, cross-source duplicate checks, and deadline extraction from feed item text. Imported items remain private drafts for review.
- Added feed failure streaks, last successful check, never-checked/overdue/failing status, approaching-deadline alerts and automatic expiry of verified opportunities.
- Expanded the institution directory with public university and national TVET/polytechnic entries based on the Universities Fund, CUE and TVET government directories. Institution profiles remain distinct from confirmation by the institution.
- Added a public “Suggest an institution” workflow. All new suggestions wait for admin review; approval publishes an unverified basic profile.
- Simplified the public navigation, moved “Study & work abroad” to the first popular-search position, made the menu button prominent blue, removed public county, map and directory total counts, and removed the repeated WhatsApp menu item (the existing floating WhatsApp contact remains).

## Upload notes

1. Upload the changed project files to the existing GitHub repository.
2. Keep the existing Render persistent disk and `schools.sqlite`; the schema additions are additive and run at application startup.
3. After deployment, open Admin → Global Opportunities → Settings & systems. The pathways should show enabled by default and can be switched off/on there.
4. Add official HTTPS sources under “Discovery sources & health”. Supported sources include RSS, Atom and public pages whose links identify scholarships, admissions, programmes, jobs or vacancies. Check each imported draft and verify original deadlines and eligibility before publishing.
5. Review community institution suggestions under Admin → Institutions. Approval publishes an unverified directory profile; the source note states whether it came from a public higher-education or TVET directory. Confirm accreditation, programme approvals and admissions directly before changing trust status.

## Important operational notes

- Automated discovery is currently scheduled by the application's existing background scheduler and can also be run manually from the admin page or by the configured cron endpoint.
- Verified opportunities are matched automatically to active applicant profiles; suitable matches are published as recommendations in the applicant's Kenya Schools account dashboard. No outbound email or SMS delivery provider was configured in this repository, so dashboard notifications are available but email/SMS delivery is not claimed.
- TVET programme approvals and university course status can change. Confirm current registration and course-level approvals with the relevant government registers before representing a course as approved.
- This package has been statically checked. A live Flask test-client run was not possible in the build environment because the Flask dependencies were not installed and network access to install them was unavailable.
