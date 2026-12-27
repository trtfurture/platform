# Kenya Schools — Release 35: Advertising screen refinement

This is a small overlay patch for the Release 34 package already uploaded.

## Upload
Extract this ZIP into the existing GitHub repository, preserving the `platform-main/` folder structure, and commit/push the changed files together. Do not upload a database, overwrite uploads, or replace environment variables.

## Included changes
- Screens 01 and 02 appear immediately after the homepage hero and before the institution photo showcase.
- Screens 03 and 04 appear immediately after the institution photo showcase.
- Screen 01 alone uses the premium oval treatment. Screens 02–04 use wide, low-chrome, full-width layouts.
- Empty placements rotate through the site's existing featured school/campus photos instead of showing generic advert cards or placeholder sales copy.
- Existing active advertiser campaigns remain intact. Only old first-party demo/house campaigns pointing to the generic advertising packages page are deactivated, so empty slots return to the scenic default.
- Advert media remains clickable across the whole creative and routes through the existing click-tracking endpoint to the campaign's configured destination. The visible in-ad booking CTA has been removed.
- Admin campaign selection and screen summaries are simplified; the selected screen's placement type is stated in the editor.
- Mobile screens use the available viewport width without thick card walls or intrusive padding.

## Files
9 changed project files plus this note. The app migration is additive and does not replace or delete advertiser campaigns, uploaded media, or the database.

## Checks performed
- Python compilation passed.
- Jinja parsing passed for all 65 templates.
- `node --check` passed for the updated ad-studio JavaScript.
- The demo-campaign retirement SQL was tested: a matching house campaign is paused while a real advertiser campaign remains active.
- Live browser/Render verification has not been performed in this environment.
