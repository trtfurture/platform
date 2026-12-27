# Kenya Schools — Release 32: one-upload national discovery and search visibility

## What this release adds

- Backward-compatible SQLite migrations for `schools.sub_county` and `schools.constituency`, with lookup indexes. No database file is included and no existing school IDs or uploaded media are replaced.
- Public directory searches now include sub-county and constituency terms and filters.
- County school pages link to populated town, constituency and sub-county pages. County-scoped URLs avoid mixing similarly named localities from different counties.
- National and county landing pages for pre-primary/nursery, primary, junior, secondary, senior, private, public, boarding, day, boys, girls and mixed school searches, where there are enough matching records.
- County-level college / TVET and university pages, plus C1–C4 senior-school cluster routes.
- The sitemap includes locality/category pages only when there are at least three current published records. Pages below that threshold are `noindex,follow`.
- Study-abroad guides for Kenyan applicants, scholarships, courses, universities, international programmes and overseas jobs, with concise next steps. Official-source link lists are collapsed by default so the application journey stays clear.
- An interactive Leaflet world map linking to country guides, plus the existing national schools map. World pins are country reference locations, not university or campus locations.
- A private Google Search Console dashboard for clicks, impressions, CTR, average position, top queries, top landing pages, country/device rows, submitted sitemap status and single-URL inspection.
- The previous Release 31 compact Abroad hub and live institution discovery are included in this unified patch.

## Important: no ranking guarantee

This release improves page coverage, crawlable internal links, content structure and measurement. It cannot guarantee that Google will rank Kenya Schools first or display multiple results above competitors. Locality pages are intentionally withheld from indexing when the available directory data is too thin. Do not bulk-import unverified or copied competitor records.

## Four connected search territories

1. **Kenyan education:** broad national search, school types, Grade 10/C1–C4, and county/constituency/sub-county/town pages generated only from published records.
2. **Study abroad:** Kenyan applicant guides, scholarships, universities, courses and country destinations.
3. **International opportunities:** separate study/fellowship/internship and overseas employment guide paths; public opportunity cards remain manually reviewed.
4. **Education maps:** the existing national school map and a country-level international destination map. Both label approximate reference pins separately from exact institution coordinates.

The target keyword families are documented in `SEO_KEYWORD_MAP.md`. They are query themes to measure, not claims of search volume or guaranteed rankings.

## Google Search Console connection (one-time setup)

The admin page is `/admin/search-performance`.

1. In Google Cloud Console, create or select a project and enable the **Google Search Console API**.
2. Create a service account and download a JSON key. Keep this file private; do not upload it to GitHub or share it in chat.
3. Open Google Search Console and add the service-account email as a user on the property's access settings. The property must be the verified domain property `sc-domain:kenyanschools.co.ke`, or use the exact URL-prefix property in the environment variable if that is the property you verified.
4. In Render → Kenya Schools service → Environment, add:
   - `GOOGLE_SEARCH_CONSOLE_SERVICE_ACCOUNT_JSON` = the full contents of the service-account JSON key.
   - `GOOGLE_SEARCH_CONSOLE_PROPERTY` = `sc-domain:kenyanschools.co.ke` (or your exact verified URL-prefix property, such as `https://kenyanschools.co.ke/`).
5. Deploy this release. Sign into `/admin/search-performance` and select **Refresh Search Console data**.

The report requests the latest 28 complete days ending three days before the current date because Search Console data is delayed. Query and page rows are limited to the API's returned top rows and can omit low-volume queries. Search Analytics is not a complete count of all indexed pages. The sitemap table shows sitemap submission/indexing counts returned by Google; URL Inspection checks one URL at a time and reports Google's stored inspection state.

If Search Console API access is not connected, the page explains setup and displays no invented statistics.

## Data-safety notes

- No SQLite database is included.
- No school, campus, account, review, message, listing, payment or uploaded media records are replaced by this patch.
- Two school locality columns and their indexes are added by an idempotent migration; all existing records default to blank locality values until verified data is supplied.
- The GSC service-account JSON must be stored only in Render environment variables, never in the repository.
- The world map uses open map tiles from OpenStreetMap and country-centre reference coordinates; the map explicitly identifies these as destination references rather than university locations.

## Upload

Extract this ZIP into the root of the existing GitHub repository, preserving the included `platform-main/` relative folder structure. Review changed files, commit and push. Do not upload a database backup as part of this release. Existing Render deployment should continue using its persistent database and uploads storage.

## Checks run

This package is statically validated with Python compilation, Jinja template parsing and JavaScript syntax checks, plus focused SQLite schema/SQL checks where feasible. A full production Render deployment and Google Search Console API call cannot be performed from the build environment; verify the deployed app and Search Console connection after pushing.

## Applicant-source measurement and consent

New Global Opportunities applicant records can retain first-touch source, landing path, referring host and UTM campaign tags only when the visitor has enabled the existing optional analytics choice. No IP address is added to applicant attribution. Visitors who decline analytics are not source-attributed and appear as `not measured` in the dashboard. Attribution is a partial signal, not a complete count of Google conversions. The report compares this consented source signal with Search Console clicks and impressions; it must not be described as full-channel conversion attribution.

## National data source coverage

- TVETA's public register can be searched by institution, registration number and county and separates registered/licensed, non-compliant and deregistered institutions. The importer/discovery process must preserve the current registration state and check the licence expiry date: https://tveta.go.ke/accredited-institutions
- CUE's approved-university and approved-programme lists are official sources for university recognition and programme approval: https://www.cue.or.ke/index.php?Itemid=492&id=81&option=com_phocadownload&view=category
- The Ministry's NEMIS overview explains the role of the national education management system. It contains learner and institution management data; do not attempt to scrape restricted learner or staff records: https://www.education.go.ke/nemis
- KEMIS describes a national institution management platform and institution onboarding. Its administrative data should be accessed only through an authorised data-sharing arrangement, not scraped from restricted functions: https://kemis.go.ke/
- The World Bank Kenya Schools geospatial dataset is historical (2017 release) and CC BY 4.0. It may be evaluated as a baseline only after obtaining the dataset and preserving attribution; it is not included in this ZIP: https://datacatalog.worldbank.org/search/dataset/0038039/kenya-schools
- KNBS / Ministry school census reports provide valuable aggregate coverage by county, constituency and sub-county. Aggregate totals do not identify every school and must not be converted into invented individual profiles.

The currently included `public_senior_schools_2026.csv` import is limited to the C1 source file already present in the uploaded project. It records the supplied sub-county in `schools.sub_county`; it does not infer town or constituency. The list remains source-attributed and unverified until each entry is checked. No claim is made that this release imports the complete national school register.


## Changed files in this patch

- `APP_RELEASE`
- `app.py`
- `requirements.txt`
- `SEO_KEYWORD_MAP.md`
- `RELEASE_31_COMPACT_ABROAD_LIVE_DISCOVERY.md`
- `UPLOAD_RELEASE_32_NATIONAL_DISCOVERY_SEARCH_VISIBILITY.md`
- `static/css/global-opportunities.css`
- `static/js/app.js`
- `static/js/institution-discovery-live.js`
- `templates/admin-directory-manager.html`
- `templates/admin-search-performance.html`
- `templates/directory.html`
- `templates/global-country.html`
- `templates/global-world-map.html`
- `templates/map.html`
- `templates/opportunities-abroad.html`
- `templates/partials/admin-nav.html`
- `templates/partials/footer.html`
- `templates/partials/head.html`
- `templates/privacy.html`
- `templates/study-abroad-guide.html`
