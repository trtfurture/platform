# Kenya Schools — Release 19: one combined upload

This is a cumulative code patch for the existing `trtfurture/platform` repository. It carries forward the Release 16 persistent admin workspace, Release 17 recorder, Release 18 save workflow and project links, and adds the local video editor.

## Apply once

1. Open the existing `trtfurture/platform` repository on the `main` branch.
2. Unzip this release over the existing **Release 15** project, keeping all folder paths. If Releases 16, 17 or 18 have already been deployed, the patch can also be applied over that code.
3. Commit and push the changes, then let Render deploy.
4. Do **not** replace the SQLite database. Do **not** delete or replace `uploads/`, original school photos, gallery files or advertising media.

## What the Creator Studio now does

### Record

- Admin can enable/disable the site recorder in Admin Settings.
- On browsers supporting MP4 capture, the recorder now prefers MP4/H.264.
- Browsers that only support WebM continue to record WebM; the editor below converts that recording to MP4.
- Existing save-to-PC workflow remains available for the original recording.

### Edit an existing video

- Click **Edit / convert this recording** after a new recording, or choose **Choose video from PC** to import a saved video.
- Import is local: the file is not posted to Flask, stored in `uploads/`, or written to SQLite. WebM and MP4 files that play in the browser are the recommended sources. MOV/M4V and other formats depend on the codecs installed in that browser; MKV/AVI/3GP may need a browser-playable conversion first.
- Trim with start/end fields and timeline sliders.
- Crop with Original, 16:9, 9:16, 1:1, 4:5 or 4:3 framing, with horizontal/vertical crop positioning.
- The WhatsApp Status preset applies vertical 9:16 framing and selects no more than 90 seconds from the current start point.
- Export an MP4 using H.264 video, AAC audio when present, `yuv420p` pixel format and fast-start MP4 layout.
- Choose source resolution, a 1080p maximum or a 720p maximum. The social presets never upscale a smaller source.
- Quality options use CRF 16, 18 or 21. CRF 18 is the default high-quality choice; any re-encoding is lossy, so keep the original file as a master.
- Preview the MP4 and save it with the native Save As dialog on supported Edge/Chrome builds. Otherwise use browser downloads and Ctrl+J → Show in folder.

## Video engine / network requirements

The browser editor uses pinned `@ffmpeg/ffmpeg` 0.12.15 and `@ffmpeg/core` 0.12.10 assets from jsDelivr. The wrapper and worker are fetched as needed; the single-thread WebAssembly core is approximately 31 MB and is loaded only when the user exports the first time. An internet connection is therefore required for the first export. The core may then be reused from the browser cache.

The conversion runs in the visitor's browser using WebAssembly. The source and result are held in browser memory until saved. Large/long 4K videos can take considerable time and memory; shorter clips are safer on machines with limited RAM. The editor does not upload video data to the Render server.

The runtime FFmpeg core is GPL-2.0-or-later. The `@ffmpeg/ffmpeg` wrapper is MIT-licensed. See `THIRD_PARTY_NOTICES_RELEASE_19.md`; review licensing before exposing this as a general public video-conversion service.

## Preservation

- No database, database migration, school records, uploaded photos, gallery files, advertising media or backup files are included.
- No new SQLite table or setting is required.
- Existing admin routes, inbox, notifications, Ad Studio, owner workspace and public pages are carried forward unchanged except for the Release 19 app/version and recorder/editor assets.
- The video engine is downloaded by the browser from the pinned CDN URLs; its binary is not bundled into this patch.

## Checks performed

- `app.py` Python compilation passed.
- Jinja parsing passed for the recorder template.
- `node --check` passed for recorder JS, editor JS and service worker.
- FFmpeg filter/crop/export syntax was smoke-tested locally with a generated sample clip using the installed native FFmpeg 7.1.5 build.
- Patch contents and ZIP integrity were checked; no `.db`, `.sqlite`, `.sqlite3`, `uploads/` or school image/media binaries are included.
- A real Edge/Chrome recording, CDN download, WebAssembly transcode and Windows Save As dialog were not available to test from this environment. The feature is not yet deployed to Render.
