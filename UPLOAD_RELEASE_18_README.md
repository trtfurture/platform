# Upload Release 18 — one combined patch

This ZIP supersedes the separate Release 16 and Release 17 uploads. It contains the persistent admin workspace, admin-controlled screen recorder, improved recording-save workflow and connected project links in one patch.

## Apply once

1. Open the existing `trtfurture/platform` GitHub repository on the `main` branch.
2. Unzip this release over the existing Release 15 project, preserving all folder paths. If Release 17 is already deployed, applying these updated files over it is also fine.
3. Commit and push the changed files, then let Render deploy.
4. Do **not** upload or replace the SQLite database. Do **not** delete or replace `uploads/`, existing photos or advertising media.

## Save a recording

1. In Admin Settings, enable Website screen recorder and open Recording Studio.
2. Open one of the project links in a separate tab, or open another site manually.
3. Start recording and select the public project tab in the browser's screen-sharing prompt.
4. Return to Recording Studio and stop recording.
5. The result panel appears with a video preview, filename, format, size and duration.
6. Click **Save video to PC · choose folder**. In supported Edge/Chrome versions, select the folder in the native Save As dialog. The confirmation says it was saved to the folder you chose.
7. In browsers without the Save As API, use Edge `Ctrl+J` and choose **Show in folder**. The default is normally Windows Downloads unless the browser's download location has been changed.

The recording is held in the open Studio tab until saved. Save it before closing or refreshing that tab. The page cannot read the private absolute folder path on Windows; the Save As dialog lets you choose the exact destination directly.

## Connected projects

Recording Studio now links to Kenya Schools, Luxhari, Travel (`trave.trorinovationstech.co.ke`), Denmart Supermarket and Toror Technology. Each opens in a separate tab so you can choose it in the screen-sharing picker.

## Browser requirements

Use a current Microsoft Edge or Google Chrome browser on the secure HTTPS website. The selected screen/tab determines actual video resolution; the quality setting controls bitrate. Browser permission is required before capture begins.

## Checks

This patch was syntax-checked (Python, JavaScript and Jinja templates), checked for the expected project links and save-flow UI, and ZIP integrity checked. A real Windows browser capture and the live Render deployment have not been run from this environment.
