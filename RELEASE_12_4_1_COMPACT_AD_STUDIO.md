# Kenya Schools · Release 12.4.1 — Compact Ad Studio

## What changed

This release replaces the long advertising editor inside the admin dashboard with a dedicated visual workspace at `/admin/ad-studio`.

- The VVIP, VIP and Regular screen selectors stay at the top. Each selector edits its own campaign playlist.
- The left rail contains campaign selection and ten creative tools: text, image, video, site QR, background, fonts, layout, animation, timing and layers.
- The centre contains a 16:9 advert canvas with direct positioning for the heading, subheading, image/video focal point and QR code. The canvas can be viewed fullscreen.
- The right inspector displays the controls for the selected creative area.
- The bottom timeline supports scene selection, drag reordering, adding and removing scenes.
- Image/video files can be chosen from the media tools or dropped onto the canvas.
- Campaign and scene edits continue to save through the existing `/admin/ads/save` route.

## Existing data and media

- No SQLite database is included in this release.
- No existing image, video, SVG advert, school photograph or upload file is included for replacement or deletion.
- Existing campaign IDs and scene IDs are retained. New visual settings are added to `site_ad_scenes` using additive columns and defaults.
- Replacing a scene's media stores a new upload in the existing uploads directory. The previous media file is not deleted by this editor.
- QR images are generated on demand by `/ad-qr/<ad_id>/<scene_id>.png` using the `qrcode` package already listed in `requirements.txt`.

## Upload and verification

Use the included `UPLOAD_RELEASE_12_4_1_README.md`. Merge the patch into the existing repository; do not replace the repository with a partial folder and do not upload a database as part of this code update.

The Python file passed `py_compile`; the new JavaScript and existing application/service-worker JavaScript passed `node --check`; the affected Jinja templates loaded and rendered; the scene insert/update SQL passed an SQLite smoke test; and every image/video asset present in the supplied project ZIP was confirmed unchanged.

A full Flask/Render runtime test was not possible in this environment because the Flask dependencies could not be fetched here. No GitHub push or Render deployment was performed.
