RELEASE 22 — CUMULATIVE GLOBAL OPPORTUNITIES UPGRADE

Apply this ZIP over your current Release 21 project in the GitHub repository. It contains the Release 21 Global Opportunities foundation plus the Release 22 engine/account additions. Upload once and deploy once.

Before deployment: create/download a SQLite backup from Admin → Backups & System. Do not delete or replace the persistent database, uploads, school images, advert images/videos or backups.

After deployment: open Admin → Global Opportunities. Review applicants first. Add trusted official RSS/Atom feeds under Sources. Run checks manually. Imported items remain drafts. Verify and publish legitimate offers only when the appropriate legal authorisation is recorded. Review potential matches before releasing them.

Applicant accounts: applicants receive a permanent KS-GO-XXXXXXXX ID after registration. They sign in at /my-opportunities/login. Forgot password uses the selected security question. If that fails, an administrator can issue a single-use recovery code from the applicant account panel after independently verifying the person's identity.

Automation: the engine checks configured feeds hourly while the Render web service is awake. For reliable checks when it sleeps, add a random `GLOBAL_ENGINE_CRON_TOKEN` (32+ characters) under Render → Environment, then configure a Render Cron Job or external scheduler to POST to `https://kenyanschools.co.ke/internal/global-opportunities/engine` with the `Authorization: Bearer YOUR_TOKEN` header. Keep the token private; do not put it in a URL or source file. Example command: `curl -X POST -H "Authorization: Bearer $GLOBAL_ENGINE_CRON_TOKEN" https://kenyanschools.co.ke/internal/global-opportunities/engine`.

Plans: default study packages are BASIC KSh 600 (one country), VIP KSh 1,500 (up to three countries) and VVIP KSh 2,500 (all 11 destinations). Defaults and the 180-day monitoring period can be changed in Admin → Global Opportunities → Compliance. Each confirmed package adds five guided-application credits.

Provider accounts: approved organisations can access their private workspace and submit offer drafts. Provider subscription fees are not activated in this release; set those prices separately before charging providers.

Payment: manual payment confirmation is available only when the relevant plan controls are enabled. Do not activate paid student matching until CUE licensing or an approved licensed partner is in place. Do not charge overseas job seekers a generic placement fee.

This is a code overlay only. No database or uploads are included. See RELEASE_22_GLOBAL_OPPORTUNITIES_ENGINE.md for limitations and testing details.
