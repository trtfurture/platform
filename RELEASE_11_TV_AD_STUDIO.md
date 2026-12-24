# Kenya Schools Release 11 — TV-style Ad Studio

This is an additive application patch for the existing Flask project. It is not a replacement database or a fresh project reset.

## Advertising upgrade

- Three independent screen playlists remain: Screen 01 VVIP, Screen 02 VIP, Screen 03 regular.
- A campaign can contain 1–20 sequential scenes. Each scene can have its own headline, supporting line, image/video, destination URL, image duration and transition.
- Images support JPG, PNG and WebP up to 8 MB each. Videos support MP4 and WebM up to 30 MB each. Total request limit is 120 MB.
- Images play for their configured duration; videos play until ended, with a safety timeout and fallback when autoplay is blocked.
- Campaigns run sequentially. All scenes in one campaign finish before the next campaign on that screen starts.
- Admin can add, remove, reorder by drag/drop or up/down controls, preview, schedule, pause, edit and move campaigns between screens.
- Campaign edit history stores before/after campaign metadata and scene sequence. Impression and click counters remain campaign-level.
- Existing single-image/video campaigns are presented as one-scene campaigns without rewriting their media. When edited, the existing media is retained unless a replacement is uploaded.
- Existing uploaded files are not deleted when scenes are removed or replaced.

## UI refinement

- Moderately tightens desktop typography, homepage hero height, section spacing and card density on wide screens.
- Keeps the existing mobile layout and touch targets.
- Removes only the `REAL CAMPUS PHOTOGRAPHS` eyebrow label from the existing campus photo section; the section and school cards remain.

## Data and SEO status

- This patch does not insert fabricated schools or overwrite school records.
- The source CSV currently bundled with the project contains 204 C1 senior-school records across 47 counties, not 15 records per county and not a complete national school register.
- A public source page describes a 9,503-school C1–C4 public senior-school list transcribed from Ministry of Education December 2025 cluster lists, with records in all 47 counties. The full dataset needs to be acquired, deduplicated against the live database, attributed, and imported as a separate verified data operation. Do not create fake profiles to reach a county quota.
- Existing canonical URLs, structured data, profile image metadata, image sitemap and county landing-page rules are retained. More visitors and rankings cannot be guaranteed by code changes alone.

## Database and deployment

- `site_ad_scenes` is created through an additive migration. Existing `site_ads` records, counters, edit history, school rows and uploads are not dropped or rebuilt.
- Keep the current Render persistent disk, SQLite database, uploads and environment variables.
- Back up the live database and uploads before deploying, then apply the patch files to the existing repository root and deploy.
- After deployment, visit `/admin#advertising`, create a draft campaign with at least one scene, preview it, save it paused first, and test the public screen before enabling it.

## Validation performed

- Python syntax compilation passed.
- JavaScript syntax check passed.
- All 31 Jinja templates parsed successfully.
- SQLite schema plus additive migration and a two-scene campaign relationship test passed.
- No image, video or other existing static media asset was changed in the source tree.
- Full Flask integration tests and live Render deployment were not run in this environment.
