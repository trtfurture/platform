# Release 17 — Persistent Admin Workspace + Local Screen Recording

Release 17 is a single combined code patch containing the Release 16 persistent admin workspace fixes and the new administrator-controlled Screen Recording Studio.

## Persistent admin workspace

- The redesigned admin shell, sidebar, top bar, inbox layout, notification controls and cache-version updates from Release 16 are included.
- The root `/admin` dashboard remains connected to the dashboard handler and loads the Release 16 workspace styling.
- Ad Studio retains its dedicated editor layout.

## Screen Recording Studio

- New **Admin → Settings → Website screen recorder** control.
- Recorder is disabled by default. An administrator can enable or disable it at any time.
- When enabled, **Open Recording Studio** opens a separate, admin-protected browser tab at `/admin/recording-studio`.
- The administrator opens the public website in another tab, starts capture in the Studio, and selects the public Kenya Schools tab in the browser's native screen-sharing picker. The Studio controls are therefore not part of the captured public-site tab.
- The capture picker also permits selecting a window or full screen. Selecting the public-site browser tab is recommended for clean social-media footage.
- Quality profiles set the video bitrate (16, 24 or 35 Mbps); actual resolution is determined by the selected screen/window/tab and browser.
- Optional shared audio capture is available where the browser and selected source support it.
- The browser records locally. Release 18 replaces the earlier automatic-download behaviour with a visible preview and an explicit Save As / download step; no recording file is uploaded to the server, saved to `uploads/`, or placed in SQLite.
- The recording page is authenticated, noindex and sent with no-store cache headers. Disabling the recorder prevents new sessions and stops an already-open Studio within its next status check.

## Data and migration safety

- Uses the existing `site_settings` table with the additive key `screen_recorder_enabled`.
- No new database table or migration is required.
- No SQLite database, school records, original images, uploads, advert media or backup files are included in this patch.
- Keep the existing production database and `uploads/` directory.

## Browser notes

Use an up-to-date Microsoft Edge or Google Chrome on the secure HTTPS site. The browser will always show its native screen-sharing permission picker; recording cannot begin without the administrator choosing a source. Select the public Kenya Schools tab rather than the Studio tab to keep the controls out of the video. Enable shared audio only when the browser offers the desired tab/system-audio source.

The browser holds recording data in the open Studio tab until the take is saved. Save it before closing or refreshing the tab. See `RELEASE_18_RECORDING_SAVE_AND_LINKED_PROJECTS.md` for the final save workflow and connected-project launcher.
