# Kenya Schools — Release 33: Google recommendations, school decision data and profile corrections

## Purpose

This is an additive upgrade for the existing Flask / SQLite / HTML / CSS / JavaScript platform. It consolidates the earlier Release 31 and Release 32 changes with the useful, compatible parts of Google's suggested SEO and school-data blueprint. It does not replace the stack, site navigation, existing services, database, images or institutional records.

## Included improvements

### School profiles and better parent decisions

- Existing `/school/{slug}` URLs remain canonical. No profile URL migration to `/schools/{slug}` is made.
- Existing profile pages now have a concise, data-dependent **Fees & Admissions** section, plus clear fee-period and update-date wording.
- Existing school profiles can store a numeric fee range, its fee period (term, year, month or course), a public evidence/source URL, and the date the fee information was last updated.
- Profiles can additionally store sourced student–teacher ratio, transport routes and pathways / subject combinations.
- Directory and Guided School Finder support a maximum published fee filter. The fee period must be selected so that annual and termly amounts are never compared as though they were equivalent.
- Existing comparison pages expose the additional available details without replacing the current compare flow.
- School-owner profile updates can propose the new details. The owner does not publish changes directly: administrators review and approve them.
- Visitors can suggest missing or corrected details on an institution profile. Suggestions enter a separate moderation queue at `/admin/institution-updates`; approval is required before the public institution record changes.
- Administrators can edit the additional data in the existing directory manager.
- The institution-confirmed date is shown only when an administrator has explicitly granted the `official` trust status. A fee-information update date is labelled **updated**, not **verified**.

### Search pages and programmatic coverage

- The current domain and route structure remain in place. School profiles continue to use `/school/{slug}`.
- Existing county, town, sub-county and constituency pages are retained. The current URL style is preserved rather than creating duplicate `/counties/...` versions.
- The school directory now has county-level curriculum landing routes for IGCSE, IB, Cambridge and British-curriculum searches, alongside existing school-type and C1–C4 categories.
- Curriculum landing pages use actual curriculum/profile fields, not guessed curriculum claims.
- Filter combinations remain user-driven. An “affordable” category is not hard-coded because affordability depends on the family budget, grade and whether a fee is termly, annual or course-based.
- Locality and intent pages with fewer than three matching published records remain `noindex,follow` and are excluded from the sitemap. The three-record cutoff is an internal publication guardrail, not a Google ranking rule or guarantee. A page should also have enough original, accurate information to be useful before it is indexed.
- Existing maps and national / international destination maps remain in place.

### Freshness and structured information

- The existing sitemap continues to use each institution's actual `updated_at` date for profile `lastmod`; fee changes update that value through the existing admin, owner-review and suggestion-approval flows.
- The separate `fees_updated_at` field changes when fee data or its source/period changes. It is not presented as an independent verification date.
- Explicit administrator institution confirmation records a separate `profile_verified_at` timestamp.
- Existing Schema.org institution, WebPage and breadcrumb markup is retained. Profile metadata now describes fees and admissions and the WebPage includes `dateModified` when an actual update timestamp exists. A safe official website URL may be emitted as `sameAs`.
- No `AggregateRating` or new `FAQPage` markup is added to school profiles. The visible public reviews remain part of the profile, but Google does not guarantee review stars for School pages and applies restrictions to self-serving Organization reviews. The existing Abroad-hub FAQ markup is retained; Google limits FAQ rich results largely to authoritative government and health sites, so it is not presented as a ranking or rich-result shortcut. The concise on-page Fees & Admissions answers are visible content, not a promise of an extra Google result feature.

## What was deliberately not copied from the AI blueprint

1. **No Next.js / Supabase rewrite.** The existing Flask / SQLite stack and deployment model remain.
2. **No blind import of the supplied 25-school JSON.** The sample contains unverified fee amounts, locations, campus identities, transport routes, curriculum and boarding claims. Importing these as real published records would risk misleading parents. The names can be researched as candidate leads, but each institution and fact needs a credible source and review first.
3. **No fabricated fee structures.** Blank or unverified fees remain blank. A source and period are displayed where supplied; families are directed to confirm current amounts with the school.
4. **No competitor database scraping or copied descriptions.** Use official, licensed, public and institution-authorised sources, respecting source terms and robots rules. Discovery candidates remain separate from published records until checked.
5. **No automatic backlink exchange.** Asking institutions to add followed links in return for a badge can create unnatural linking. A neutral share badge can be considered separately, without making reciprocal followed links a condition.
6. **No automatically generated annual fee report yet.** The site should publish a fee report only after it has a sufficiently broad, dated and source-backed set of fee records and a clear methodology. Sparse or incomparable data would create a misleading report.
7. **No promise of a #1 ranking or FAQ/review rich snippets.** The work improves usefulness, coverage and measurement; search position is determined by Google and competitors' pages.

## Data and deployment safety

- New fee, source, ratio, route, pathway and profile-confirmation columns are added through idempotent SQLite migrations.
- The `institution_update_suggestions` table is new and separate. Existing schools, campuses, review records, enquiries, accounts, payments, applications, ads and uploaded media are not replaced.
- This patch ZIP contains code/templates/static assets/documentation only. It contains no SQLite database, `.env`, service-account credentials or uploaded media.
- Take a normal backup before deployment. Upload the ZIP contents over the existing repository while preserving the included `platform-main/` path structure. Commit and push the changes together. Do not upload a replacement database.
- The existing Search Console dashboard from Release 32 remains at `/admin/search-performance`. Its Google service-account credential must be configured in Render environment variables, never committed to GitHub. No metrics are fabricated while the API is unconfigured.

## Validation

Static checks: Python compilation, Jinja template parsing, JavaScript syntax and focused SQLite migration / fee-filter tests were run for this package. The full Flask application and live Render deployment were not integration-tested in this environment because the Flask runtime dependencies and production secrets/database are not available here.
