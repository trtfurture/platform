# Kenya Schools — Release 08

## What changed

- Expanded homepage advertising from two placements to three independently managed screens:
  - Screen 01 — VVIP (premium homepage spotlight)
  - Screen 02 — VIP
  - Screen 03 — regular advertising placement
- Kept the first two screens paired on the homepage, with a lower-profile landscape rectangle layout. Screen 03 is a separate wide placement where the old lower-page Campus Living promo section used to appear.
- Added an Alliance High School sample creative for Screen 01 when no VVIP advert is active. It is explicitly marked as a design example, not an official or paid school campaign. Its campus photographs are credited to Hansie453 and NevilleOmangi under CC BY-SA 4.0, with direct links to the source pages and license.
- Added WhatsApp (visible when the administrator has configured a support WhatsApp number), email, booking and website inbox routes directly below the first two screens. The regular-screen enquiry opens the website inbox with its subject prefilled.
- Updated Ad Studio to create, edit, pause, schedule, reorder and track adverts for all three placements. Image and video uploads remain supported.
- Added the regular Screen 03 enquiry option to the public advertising page. No regular-screen rate was invented; the rate is to be confirmed with the advertiser. Existing standard directory listing remains free.
- Bumped the PWA cache and static asset versions to release 08.

## Compatibility and preservation

- The existing `site_ads.slot` column and its `left` / `right` constraint remain intact for backward compatibility.
- An additive `site_ads.placement` column identifies `screen1`, `screen2`, or `screen3`. Existing rows are migrated automatically: legacy `left` adverts become Screen 01; legacy `right` adverts become Screen 02.
- Screen 03 is stored with legacy `slot='right'` plus `placement='screen3'`; no destructive table rebuild is required.
- Existing school records, uploaded images, media, contact data, pricing records and payment settings are not intentionally changed by this release.
- Existing static image files were not replaced or edited. The Alliance example uses two remotely hosted Wikimedia Commons photographs and links to their attribution/licence pages.

## Pricing mapping

The currently published promotion tariff remains unchanged:

- VVIP / Screen 01: KES 6,000 (30 days), KES 11,000 (60 days), KES 15,000 (90 days).
- VIP / Screen 02: KES 3,000 (30 days), KES 5,500 (60 days), KES 7,500 (90 days).
- Regular / Screen 03: rate confirmed directly before booking; no amount was created or overwritten in code.
- Free standard directory listing remains distinct from paid regular-screen advertising.

## Verification performed

- Python syntax compilation passed.
- Jinja syntax parsing passed for all 29 HTML templates.
- JavaScript syntax check passed for the existing homepage application script.
- SQLite compatibility test passed for an existing two-slot database migrated with the new `placement` column and a third placement row.
- Original image files were compared against the supplied source archive; existing images remain unchanged.

## Deployment

Apply the targeted patch to the existing GitHub repository root after backing up the repository and production SQLite database. Deploy on Render, then verify `/healthz` reports `ks-2026-12-24-release-08` and inspect the three placements in Admin → Ad Studio.
