# Release 34 — Five-outcome leadership scorecard

## Purpose
Move Kenya Schools from feature delivery to evidence-led market leadership across five outcomes: coverage, visibility, trust, engagement and authority. This release adds a private admin scorecard that reports current baselines from the live database and connected Google Search Console data. It does not fabricate targets, rankings or external endorsements.

## Included
- Private `/admin/leadership-scorecard` dashboard accessible only to an authenticated administrator.
- Coverage measures: published institutions, represented counties out of 47, core-complete profiles, institution category mix and C1–C4 records. The dashboard identifies counties with no published records; it does not claim populated counties are complete.
- Visibility measures: latest actual Search Console clicks, impressions, CTR, average position, saved snapshots and sitemap submitted/indexed counts. When Search Console is not configured, the scorecard displays no invented values and links to setup.
- Trust measures: recognised/verified trust states, profiles with fee data, profiles with fee update timestamps, approved reviews, owner-managed profiles and pending corrections. Fee freshness is displayed separately from profile trust.
- Engagement measures: 30-day page views, pseudonymous browsers, repeat page-view browsers, comparison-page views, school and portal enquiries, contact submissions, applicant profiles and opportunity application requests. Labels explain the limits of those measures.
- Authority evidence register: admins can record an external public reference from a school, university, education organisation, publisher or other organisation. Records remain pending until an administrator opens the evidence page and verifies that it genuinely cites, links to or documents Kenya Schools. Rejected and pending references are not counted as earned authority.
- Admin navigation link under Growth & Visibility.

## Five measurable outcomes
1. **Coverage:** become one of Kenya's most comprehensive verified education directories. Measure published institution inventory, distinct counties represented, category coverage, record completeness, and source/verification status.
2. **Visibility:** win valuable Google searches across counties, school levels and international opportunities. Measure Search Console clicks, impressions, CTR, average position, query mix, landing pages and sitemap reporting. Rankings are not guaranteed.
3. **Trust:** provide better fees, admissions, contacts, reviews and institution information. Measure profiles with trusted status, dated fee evidence, contact completeness, approved reviews and correction queue resolution.
4. **Engagement:** turn visitors into comparisons, enquiries, applications and returning users. Measure analytics events and actual enquiry/application records separately; do not treat page views as completed actions.
5. **Authority:** earn genuine recognition and references from schools, universities, education organisations and publishers. Measure only external references whose public evidence has been manually checked.

## Database and data safety
- Adds one table, `leadership_authority_references`, through an idempotent migration.
- No existing schools, campuses, accounts, reviews, messages, adverts, payments, applications, uploaded media or settings are replaced.
- No database file, backup, `.env`, credentials or uploaded media is included.
- No competitor data is imported.

## Validation
Python compilation, Jinja template parsing, JavaScript syntax checks and focused SQLite migration/scorecard query checks are performed before packaging. A live Render deployment and connected Search Console API cannot be validated from the build environment.
