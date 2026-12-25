# Upload Release 17 — one combined patch

This ZIP combines **Release 16's persistent admin workspace** with the new **administrator-controlled local Screen Recording Studio**. It supersedes the separate Release 16 ZIP, so you only need this one upload.

## Apply once

1. Open your existing `trtfurture/platform` GitHub repository on the `main` branch.
2. Use the Release 17 ZIP as a code patch over the existing Release 15 project. Keep the folder structure exactly as packaged.
3. Commit and push the changed files. Let Render deploy the new commit.
4. Do not upload or replace a SQLite database. Do not delete or replace `uploads/` or your existing photos and advertising media.

If Release 16 has already been deployed, this combined patch is also safe to apply over it: the Release 16 workspace files are included and the same versions are simply refreshed alongside the recorder feature.

## Enable screen recording

1. Sign in to the Kenya Schools admin area.
2. Open **Settings** and find **Website screen recorder**.
3. Select **Enable screen recorder**, then choose **Open Recording Studio**.
4. In the Studio, open Kenya Schools in a separate tab.
5. Select a quality profile and, when needed, enable shared audio.
6. Select **Choose screen & start**. In the browser's sharing picker, choose the **Kenya Schools public-site tab**, not the Recording Studio tab.
7. Browse the public website normally. Return to the Studio tab to stop and save the video to your PC.

The generated file is local to your computer; it is not uploaded to the website. Use the Admin Settings control to disable the feature when finished. Disabling it also stops a recording that is still active in an open Studio tab.

## Browser requirements

Use a current Microsoft Edge or Google Chrome browser on `https://kenyanschools.co.ke`. Screen recording requires the browser's native permission prompt; the website cannot start recording silently. The selected display's actual resolution determines the output resolution, while the quality menu controls bitrate.

## Included checks

Python compilation, all Jinja template parsing, JavaScript syntax checks, ZIP integrity, database-setting upsert compatibility, and source/media-preservation checks were performed. Full live Render deployment and an actual Windows browser capture test were not possible from this build environment.
