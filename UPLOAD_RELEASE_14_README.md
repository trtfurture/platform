# Upload Release 14

This is a cumulative code patch containing the previous admin/inbox workspace and the new homepage, four-screen advertising, institution discovery, school-owner claim/workspace and SEO updates.

1. Extract the ZIP.
2. Open the existing `trtfurture/platform` GitHub repository on `main`.
3. Merge the extracted files into the repository root, keeping folder paths intact. Replace only files present in the patch and add new files.
4. Commit and let the existing Render service deploy.
5. Do not upload a replacement SQLite database. Do not delete or replace `uploads/`, storage, school photos, or advertiser media.

After deployment, check:
- `/` — homepage order and all four screen placements
- `/sitemap.xml`, `/robots.txt`, `/llms.txt`
- `/international-schools-in-kenya`
- `/school-owner/login`
- `/admin/ad-studio` and `/admin/claims`

The database changes are additive and idempotent. Existing advertiser campaigns and their timings are preserved; only first-party Kenya Schools house campaigns are normalized. The patch does not contain the production database or user-uploaded media.

**Important data limitation:** the supplied national senior-school CSV contains 204 C1 entries. C2–C4 school records have not been imported, so the requested target of approximately 15 genuine schools per county is not yet met. The new structured cluster field supports C1–C4, but additional verified source data is required; no school names or county totals have been invented.

This code was syntax-, template-, migration- and smoke-tested, but a full live Flask/Render deployment test was not available in the build environment. Do not treat the release as deployed until Render reports a successful deployment and the checks above pass.
