# Release 18 — Recording save clarity and connected projects

Release 18 is a cumulative patch containing the persistent Release 16 admin workspace and Release 17 administrator-controlled screen recorder, with a clearer local-save workflow and a connected-project launcher.

## Recording save workflow

- Stopping a recording no longer silently starts a download. The Studio clearly says that the video is ready but **not yet saved to a PC folder**.
- The Studio shows a local video preview, filename, format, file size and recording duration.
- **Save video to PC** opens the browser's native Save As picker on supported Microsoft Edge / Chromium browsers, so the administrator can choose the destination folder.
- Where the native picker is unavailable, the browser download is used. The Studio explains that the user can press `Ctrl+J` in Edge and choose **Show in folder**; the usual default is Windows Downloads unless Edge's download location has been changed.
- The Studio cannot read or display a private absolute Windows path. The native picker allows the user to choose and see the folder directly; the browser does not disclose that full path to the webpage.
- The video is kept temporarily in the open Studio tab until saved. Closing or refreshing the tab before saving discards the unsaved in-memory recording.
- Saved videos are not uploaded to the website or stored in SQLite.

## Connected project launcher

The Studio now includes new-tab links for the known connected projects:

- Kenya Schools — `https://kenyanschools.co.ke/`
- Luxhari — `https://luxhari.co.ke/`
- Travel — `https://trave.trorinovationstech.co.ke/` (exact subdomain supplied for this update)
- Denmart Supermarket — `https://denmart.co.ke/`
- Toror Technology — `https://trorinovationstech.co.ke/`

Each link opens in a separate tab. The screen-sharing picker can then capture whichever project's tab the user selects. No external site is embedded inside Kenya Schools.

## Preserved

- Release 16's persistent admin workspace, dashboard/inbox styling and notification wiring.
- Release 17's admin-controlled enable/disable setting and local-only browser capture.
- Existing database, school records, user photos, uploads and advertising media are not included in this code patch and are not modified.
