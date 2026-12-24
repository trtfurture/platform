# Kenya Schools — Release 14

Cumulative code patch: Release 13 admin workspace/inbox plus Release 14 national discovery and school-owner workspace changes.

## Homepage and advertising

- Public ad placements are named **Screen 01**, **Screen 02**, **Screen 03** and **Screen 04**. The public homepage no longer labels the screens Basic, Regular, VIP or VVIP.
- Screens 01 and 02 appear first. The six existing photo-led school cards remain, followed by up to seven additional photo-led institution cards. Screens 03 and 04 appear after the campus showcases, side by side on desktop. The Schools by County section follows them.
- The lower two screens use independent playlists and can run separate campaigns. First-party house scenes have varied durations and transitions; existing advertiser campaign timings are not changed by the timing migration.
- The public ad playback does not display the old progress strip.
- The ad editor exposes four independent screen tabs.
- The public Campus Living route `/campus-living` now redirects to `https://trorinovationstech.co.ke/` instead of showing the old empty local-property state. The legacy route is removed from the sitemap.

## Institution profiles and images

The additive seed adds missing profiles for Strathmore University, KMTC Karen Campus, JKUAT, Alupe University, Mount Kenya University, Pwani University, Brookhouse School, St. Paul's University, Potterhouse School and SABIS International School – Runda. Existing matching records are skipped and never overwritten. The existing Kenya Utalii College profile is reused rather than duplicated.

Seven additional image-backed profiles are placed after the existing homepage photo group: Strathmore University, KMTC Karen, JKUAT, Alupe University, Mount Kenya University, Pwani University and Brookhouse School. Their matching image sources and licence/author information are recorded in `PHOTO_SOURCES.md`. Potterhouse, SABIS, St. Paul's and Kenya Utalii College remain linked text cards until exact-match campus photographs with suitable reuse rights or institution-supplied photographs are available.

The new image mappings use Wikimedia Commons URLs and attribution; image binaries are not bundled in this patch. Existing project images are not replaced. Existing user-uploaded cover photos and galleries are preserved by the existing photo-default logic.

## School-owner claims and limited workspace

- A person claiming a school chooses a password in the claim form. The password is stored as a bcrypt hash and is not made usable until an administrator approves the claim.
- On approval, the system provisions a separate, limited school-owner account. The owner signs in at `/school-owner/login` using their phone number or email and chosen password.
- Owners can submit changes to the profile description, official website, contact information, curriculum/programmes, fees information, video link and cover photograph.
- Owners can submit intake, admissions and open-day notices.
- Owner submissions remain **pending** until an administrator approves them. Approved intake notices appear on the public school profile.
- Administrators can approve/reject profile changes and intake notices, and enable/disable owner access.
- Owners cannot access the admin dashboard, database, school ownership, county, category or senior-school cluster fields.
- Pending claims created before this release have no password hash. If one of those old claims needs owner login, the claimant must submit a new claim after this release is deployed.

## Senior-school clusters and county coverage

- Adds a dedicated `senior_school_cluster` database field and migrates existing imported C1 records into it without changing other curriculum text.
- The directory has a structured C1 filter and administrators can maintain C1–C4 on a school profile.
- The supplied `public_senior_schools_2026.csv` currently contains 204 C1 entries. C2, C3 and C4 names have **not** been imported in this release. County totals are not padded with invented names, and county pages with fewer than three published profiles remain noindex until they have enough useful content.
- The requested target of roughly 15 genuine institutions per county therefore remains a data-expansion task. The code is ready to store C1–C4 separately, but the full verified national school list is still needed before that target can be claimed.
- Adds an international-schools landing page. It is indexable only when there are at least three matching published profiles; otherwise it stays noindex until the inventory is substantial enough.

## Search and AI discovery

- Adds `/llms.txt` as a concise, public guide to the directory and its canonical pages. This is an emerging crawler/AI discovery convention, not a ranking guarantee or a substitute for structured data.
- Keeps the XML sitemap and robots policy, includes the international-schools landing page when its inventory is sufficient, and emits image locations without the deprecated image-title element.
- Published school profiles remain the canonical image landing pages and retain their structured data and image metadata.
- The code does not submit the site to Google Search Console or Bing Webmaster Tools. After deployment, submit `https://kenyanschools.co.ke/sitemap.xml` in the verified Search Console and inspect the homepage, international directory and several school profiles. A crawl request is not a guarantee of indexing or ranking.

## Release 13 admin/inbox work included

This cumulative patch also includes the previous admin workspace and inbox improvements: separate admin pages, a compact priority sidebar, writer list beside the selected chat, website/WhatsApp as separate contact choices, device-level conversation continuation, site/app unread notifications, and editing/deleting the administrator's own website replies.

## Data safety

- Code/templates only. No SQLite database, production backup, `uploads/`, user media or school photo binaries are included.
- All database changes are additive and idempotent: new owner tables, a new cluster column and new owner/intake records. Existing school rows, messages, prices, reviews and visitor events are not reset.
- Existing advertiser campaigns are not renamed, deleted or retimed. Only first-party Kenya Schools house campaign titles/timings are normalized.
- The patch does not change Render environment variables or the persistent disk configuration.

## Upload

1. Extract this ZIP.
2. Merge its contents into the root of the existing `trtfurture/platform` repository on `main`, preserving the folder structure.
3. Commit and let the existing Render service deploy.
4. Do not replace the live SQLite database or delete `uploads/`, storage folders or existing image assets.
5. Test the homepage, `/sitemap.xml`, `/robots.txt`, `/llms.txt`, `/international-schools-in-kenya`, `/school-owner/login`, `/admin/ad-studio` and `/admin/claims`.

## Checks run

- Python syntax compilation.
- Full SQLite schema migration twice (idempotency), additive institution/C1 import and four-screen queue checks.
- Owner account/update/intake SQL smoke tests.
- Jinja compilation for all templates and representative homepage/owner-page renders.
- JavaScript syntax checks for the ad studio, admin workspace and main app scripts.
- Original project image files compared by SHA-256; no original image binary was changed or removed.

A full live Flask/Render integration test was not possible in the build environment because the full runtime dependency set was not installed. This is prepared code, not a claim that it has already been deployed.
