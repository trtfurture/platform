# Kenyanschools.co.ke — implementation notes and launch checklist

## Search-result competition snapshot

The public competitor pages I checked describe materially larger datasets than the records in this supplied project. These figures are each site's own published claims, not an independent audit:

- SchoolRegistry Kenya says it lists 78,648 schools across 47 counties and 305 sub-counties, with 67,023 schools pinned at their own positions. Its own methodology describes sources including 2010 and 2016 Ministry registers, and distinguishes exact positions from approximate or untrusted ones: https://schoolregistrykenya.com/ and https://schoolregistrykenya.com/how-we-verify
- ShuleZote says it has 38,660 school pages across all 47 counties: https://shulezote.co.ke/about/
- KenyanSchools.org currently describes a secondary-school directory with about 1,066 records across 47 counties: https://kenyanschools.org/
- The supplied project starts from a 204-row C1 senior-school import and five seed institutions. These are not like-for-like counts: one competitor's figure is a mixed primary/secondary/other register, another is school pages, and the 1,066 figure is secondary schools only.

The practical lesson is to grow coverage with a documented, deduplicated data pipeline, not to imitate headline counts blindly. Compare each record's source, date, school level, status and location precision before using it as a public fact.

## What this code update adds

- Adds optional campus latitude/longitude fields to school records, with a backward-compatible SQLite migration.
- Allows institution submitters to supply both coordinates, subject to the existing review/approval process; administrators can correct or add the coordinates in the school editor.
- Adds `/map`, an interactive OpenStreetMap/Leaflet map that plots only published records with coordinates in Kenya's approximate bounding range. County, type and text filters are available. The map is capped at 2,500 displayed pins per view.
- Adds a map and directions section to each school profile. A profile with coordinates uses the coordinate. A profile without coordinates uses a clearly labelled name/locality map search, not a claim that the pin is exact.
- Adds a crawlable `<img>` element for the school profile hero image and makes school-specific images the preferred Open Graph/Twitter preview where available.
- Adds an image sitemap extension to `/sitemap.xml` for published profile logos, cover photographs and gallery images.
- Adds `/map` to the regular sitemap and county/type landing-page URLs only when there are at least three matching school records.
- Extends `noindex,follow` to thin directory pages with fewer than three results, preventing empty public/private/boarding county pages from becoming indexable.
- Improves national and institution-profile titles/descriptions and adds profile `WebPage`, education-organisation and breadcrumb structured data.
- Uses `https://kenyanschools.co.ke` as the production canonical origin, redirects HTTP and alternate hosts (including `www` and the Render hostname) to the canonical host, and keeps generated canonical URLs, Open Graph URLs, QR links and sitemap URLs consistent.

## Important data limitation

The supplied project contains a 204-row C1 senior-school import plus five initial seed institutions; this is not a complete national register of primary, junior, secondary, private, public, special-needs, college, TVET and university records. The map displays only stored coordinates. This code does not fabricate school records, photos, fees, rankings or exact campus pins.

## Before deploying

- [ ] Keep the Render service on the Python/Flask start command from `Procfile` / `render.yaml` (`gunicorn app:app --workers 1 --threads 8 --timeout 120`).
- [ ] Back up the live SQLite database and uploads before replacing files.
- [ ] Deploy the changed `app.py`, templates, `SEO_KEYWORD_MAP.md` and this file.
- [ ] Confirm the custom domain resolves and HTTPS works for both `kenyanschools.co.ke` and the chosen `www` redirect target.
- [ ] Confirm Render has `CANONICAL_SITE_URL=https://kenyanschools.co.ke` (also included in `render.yaml`) and the response canonical host is always this domain, not the Render hostname or `www`.
- [ ] Open `/robots.txt`, `/sitemap.xml`, `/map`, `/schools`, a populated county page and at least one school profile.
- [ ] Confirm image sitemap entries point to fetchable school logos/campus photographs and profiles show their own real photo in `og:image` where available.
- [ ] Test `/map` with one reviewed coordinate and confirm that its pin opens the right school profile; test a profile without coordinates and confirm it is labelled approximate.
- [ ] Test both coordinate fields blank, both valid, only one field filled, and out-of-range values on the institution form and admin editor.
- [ ] Validate JSON-LD with Schema Markup Validator; test the homepage and representative profile URLs with Google's URL Inspection and Rich Results Test where relevant.
- [ ] Submit `/sitemap.xml` in the domain's Google Search Console property and inspect the homepage, `/schools`, `/map`, one county page and several profile pages.
- [ ] Verify the domain property and both `www` and non-`www` host variants in Search Console; make one canonical host and redirect all alternate versions to it.


## Reliable data sources to expand coverage

The current ZIP does not contain a complete national institution register. These are potential source streams to assess and attribute before importing:

- **Basic schools and coordinates:** the World Bank Data Catalog's *Kenya - Schools* dataset says it covers primary and secondary schools, was provided by Kenya's Ministry of Education, is public, and is licensed CC BY 4.0. Its metadata was last updated 20 January 2023, so treat it as historical until reconciled against current registers. Dataset page: https://datacatalog.worldbank.org/search/dataset/0038039/kenya-schools
- **TVET institutions:** TVETA maintains a live register with registration numbers, categories, institution type, county, licence expiry and status. Keep registered/licensed, non-compliant and deregistered records clearly distinct; never label every register entry as accredited. Register: https://tveta.go.ke/accredited-institutions?status=1
- **Universities:** the Commission for University Education publishes approved-university lists and academic programme lists. The current search result references the approved list as at 5 November 2026 and programmes as at 15 November 2026. Preserve the source date and status on every record. CUE directory: https://www.cue.or.ke/index.php?Itemid=492&id=81%3Aapproved-academic-programmes-dec-2023&option=com_phocadownload&view=category
- **School census context:** KNBS published the 2024 Kenya School Census describing institutional characteristics, enrolment, staffing, infrastructure, WASH and special-needs data. Use it to inform dated data pages and cross-check totals; it is not automatically a school-by-school import file. Report: https://www.knbs.or.ke/reports/2024-kenya-school-census/
- **KEMIS:** the Ministry's Kenya Education Management Information System is the emerging central data platform. Its access is role-based; use only public datasets or data the institution/Ministry has authorised for public redistribution. Do not scrape behind a login. https://kemis.go.ke/

For each imported record store `source_name`, `source_url`, `source_date`, `licence`, `last_checked`, and a verification status. Keep the raw source file and a reproducible import script. Deduplicate using institution name + county/sub-county + registration/code where available; never silently merge two different schools with similar names. Add the CC BY 4.0 attribution text wherever that source's records are displayed.

## The biggest growth requirement

The `/map` page is built, but it will not have individual school pins until latitude/longitude is added to the school records. At present, no imported school coordinates are supplied by the 204-row C1 source. The map stays available as a page, but the code keeps it out of the index/sitemap until it has at least three mapped records. The school profile shows a clearly labelled name/locality map search until a campus coordinate is confirmed.

The project must acquire a substantially broader, deduplicated institution dataset from reliable sources and schools themselves. Store source, source date, institution type, county, sub-county, ownership, school level, official website, contact details and coordinates where available. Mark uncertain or approximate data explicitly. A directory with only a few hundred entries cannot cover the same exact-name search landscape as an established directory containing tens of thousands of records.

## External actions still required

- Google Search Console: URL Inspection, sitemap submission, indexing review, query/page reports and image-search reporting.
- Google Business Profile: the Search/Maps local pack is separate from the map embedded on this website. Only create a profile for the directory operator if it has a real eligible customer-facing location and makes in-person contact; do not create fake locations or claim schools as locations owned by the directory.
- Outreach: get real institutions to claim, correct and enrich their listings; earn links from schools, education partners and reputable Kenyan education organisations.
- Editorial: publish sourced, dated guides on senior schools, school fees, admissions, school terms and school selection. Refresh them when official information changes.


## December 22, 2026 — crawlability and county-map upgrade

The December update makes the following changes without replacing the live SQLite database:

- `/robots.txt` explicitly allows all public paths and disallows only `/admin` and `/admin/`; it points to the canonical `/sitemap.xml` and uses a short cache lifetime. Static assets, uploads, school profiles, the public directory and the map are not blocked by this application rule.
- `/map` is now an indexable landing page even when only a small number of exact campus coordinates have been submitted. It shows exact campus coordinates separately from approximate county-seat reference markers. The latter are explicitly labelled as county references and must not be used for school directions. Filtered map URLs remain `noindex,follow`.
- The homepage now links to populated county directories with visible profile counts, improving navigation and crawl paths to deeper listings.
- Added Swahili search landing pages at `/shule-za-kenya` and `/shule-za-{county}`. These reuse the same published school records; they do not create duplicate institution records. Thin county pages remain noindex.
- Directory pages now emit `CollectionPage`, `ItemList` and `BreadcrumbList` JSON-LD based on the actual visible school records. Removed duplicate school-profile JSON-LD output from the profile template.
- Removed the referral landing page from the sitemap because it is a private/noindex conversion route.

### Robots warning diagnosis

The supplied Flask application already had `Allow: /` and only `Disallow: /admin` when this patch was prepared. Google Search Console's label “Indexed, though blocked by robots.txt” means Google found the URL but its then-current robots rules prevented Googlebot from fetching its contents; it can therefore show only a limited URL-based result. This can reflect an older robots file or an edge/firewall rule outside this Flask app. After deployment, inspect the exact affected URL in Search Console and run the live robots test. Confirm `https://kenyanschools.co.ke/robots.txt` returns HTTP 200, contains `Allow: /`, and has no broader `Disallow` rule. If the live test still says blocked, inspect Cloudflare/WAF/hosting rules and the exact URL path; changing page metadata alone will not resolve a robots block.

### Competitive positioning snapshot (22 December 2026)

Public pages currently make different scope claims: KenyanSchools.com advertises 36,042 records (29,097 primary, 6,493 secondary and 390 university/college listings, plus 62 international schools); KenyanSchools.org presents a narrower secondary-school resource of about 1,066 records with source notes and community corrections. These are site-published figures, not an independently reconciled count. The uploaded project includes a 204-row 2026 C1 senior-school CSV plus five seed records; it must not claim to match a broader national register until additional source datasets are reconciled, deduplicated and cited. The strategic next step is safe coverage expansion from dated official registers—not inflated totals or mass-generated thin pages.

SchoolSphere (schoolsphere.co.ke) is a school-management product, not a directly comparable public school directory. Its visible positioning is around integrated school operations/modules. Kenya Schools should compete on searchable public institution profiles, broad county coverage, transparent source/status labels, map discovery, photos, and parent/student search needs rather than copying school-management software claims.


## Direct institution contact, review trust and December 22 reliability update

Public institution profiles now offer direct call, WhatsApp, email and official-website links using the public contacts recorded on each school. WhatsApp opens a `wa.me` conversation with a prefilled note; the Gmail button opens a pre-addressed Gmail compose window, with a `mailto:` alternative for another email app. These actions are initiated by the parent's device. Kenya Schools does not send or forward those messages. The directory support address defaults to `tororinnovations@gmail.com`, but this is explicitly a support channel rather than an admissions address.

The listing form distinguishes private account-holder contact information from public institution contacts. Existing profiles need a human to confirm and populate official contact information; no private owner phone or unverified school contact should be assumed to be an admissions line.

Routine reviews are auto-published. Exact duplicate submissions are blocked for 90 days; obvious link-containing or very low-variety content is held for admin review. Admin can hide published reviews and restore hidden ones. A one-time startup cleanup hides exact duplicate approved review rows while retaining the oldest copy; rows are not deleted. Reviews are labelled as user-submitted opinions.

The `/sitemap.xml` handler was changed to materialize all SQLite query results inside its connection context, preventing the previous closed-database cursor error. Unsupported methods now get a plain HTTP 405 response rather than an application-error entry.
