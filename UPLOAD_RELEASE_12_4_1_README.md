# Upload instructions — Release 12.4.1

This is a targeted code patch for the existing `trtfurture/platform` repository.

1. Download and extract this patch ZIP on your computer.
2. Open your existing GitHub repository on the `main` branch.
3. Merge the extracted files into the repository root, keeping the folder paths exactly as shown. Replace only the files included in this patch and add the new files.
4. Commit the changes and let the existing Render service deploy from `main`.
5. After deployment, sign in to the admin dashboard and open **Ad Studio**, or go directly to `/admin/ad-studio`.

## Files included

- `app.py`
- `templates/admin-ad-studio.html` (new)
- `templates/admin-dashboard.html`
- `templates/partials/ad-campaign-editor.html`
- `templates/partials/ad-campaign-playback.html`
- `templates/partials/head.html`
- `templates/partials/footer.html`
- `static/css/site.css`
- `static/css/ad-studio.css` (new)
- `static/js/ad-studio.js` (new)
- `static/service-worker.js`
- `RELEASE_12_4_1_COMPACT_AD_STUDIO.md`

## Important — do not replace production data

- Do not delete or replace the existing repository's `uploads/`, `storage/`, school image directories or other media folders.
- Do not upload or replace a SQLite database with this code patch.
- Do not change Render environment variables or the existing persistent disk as part of this code update.
- Before restoring/uploading the SQLite backup later, confirm that the existing Render persistent disk is attached at `/var/data`. If the service is temporarily using fallback storage, do not create or restore the live database there because it may be lost on restart.

The ZIP contains code/templates only; it does not contain SQLite, school photos, advertising uploads or other user media.
