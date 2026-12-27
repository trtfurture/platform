# One-upload release — Kenya Schools Release 34

This package is a cumulative changed-files patch against the uploaded `platform-main` project. It includes the prior Release 33 files plus the five-outcome leadership scorecard.

1. Extract the ZIP into the root of your existing GitHub repository.
2. Keep the included `platform-main/` relative folder structure; do not create a nested duplicate project folder.
3. Commit and push all included changes together.
4. Do not replace your live SQLite database, uploads folder, Render environment variables, session key or secrets.
5. After Render deploys, sign in and open `/admin/leadership-scorecard`. The new reference register is created automatically by the additive SQLite migration.
6. Connect Google Search Console separately through `/admin/search-performance` if it is not already connected. The leadership dashboard will show Google metrics only after a real report has been retrieved.

The Authority register is manual evidence management: add the public third-party page, open it and verify the actual link/citation before marking it verified. A pending entry is never counted as earned authority.

No ranking position, complete national institution inventory or external endorsement is promised by this release.
