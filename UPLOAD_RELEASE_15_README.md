# Upload Release 15 — photo streak refinement

This is an overlay patch for the existing KenyaSchools.co.ke Release 14 project.

## Apply it

1. Unzip this patch.
2. Copy the included files into the root of the existing `platform` repository, preserving the folder structure.
3. Commit and push to the same GitHub branch used by Render.
4. Let Render deploy the code update.

Do not replace your production SQLite database. Do not delete or overwrite the `uploads/` directory. This patch contains no database or uploaded media.

## Included files

- `app.py`
- `templates/home.html`
- `templates/school.html`
- `templates/partials/school-card.html`
- `PHOTO_SOURCES.md`
- `RELEASE_15_PHOTO_STREAK_REFINEMENT.md`
- `UPLOAD_RELEASE_15_README.md`

The first homepage image sequence is kept separate. The new 12-card photo sequence is placed directly after it, including a licensed St. Paul's University Nairobi Campus building photo. Image credit titles are used as accurate photo alt text where available. Public school profiles no longer link outward to institution websites; their website fields remain available in admin/owner management.
