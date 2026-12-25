# Kenya Schools Release 20 — Recorder & Editor Reliability Patch

Apply this patch on top of Release 19 (or the currently deployed Release 19 code).

## Fixes
- Passes the recording's elapsed duration and captured display dimensions into the editor when using “Edit / convert this recording”.
- Handles WebM files that report an infinite/unknown duration in browser metadata by using the recorder's duration hint and seekable-range fallback.
- Reads metadata again after video data becomes available.
- Keeps native MP4/H.264 recording preferred where supported; browsers that do not support native MP4 continue recording in WebM, which can be converted in the local editor.
- Adds freeform crop: select “Free crop · drag on video” and drag a rectangle over the preview.
- Tightens the Creator Studio layout and removes the long editor quality/privacy note from the main editing area.

## Important
This is a code-only patch. It contains no SQLite database, user uploads, school photos, advert media, or replacement assets. Keep the existing database and `uploads/` directory.

## Apply
Unzip over the existing Release 19 project, preserve the directory structure, commit/push to the same GitHub branch, and allow Render to deploy. Do not upload Release 19 separately again.

## Limitations
This patch addresses the metadata failure when editing a recording made by this Studio, and adds freeform crop. It does not yet add multi-clip split/delete editing or visual effects; those require a separate timeline/export implementation and should not be represented as available until tested.
