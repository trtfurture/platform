# Kenyanschools.co.ke — SEO keyword and landing-page plan

**Purpose:** build useful entry points for parents, learners, schools and education researchers searching for Kenyan institutions. This is a researched keyword-targeting map, not a report of measured monthly search volumes. Confirm actual demand, impressions and click-through rates with Google Search Console, Keyword Planner and Google Trends.

## 1. Primary national keywords

| Priority | Search phrases to target | Primary landing page | Required page value |
|---|---|---|---|
| P1 | schools in Kenya; Kenyan schools; Kenya schools; schools directory Kenya; school directory in Kenya; find schools in Kenya; list of schools in Kenya; schools by county in Kenya | `/` | Clear national directory purpose, real directory counts, education types, county discovery, direct search and map entry points. |
| P1 | search schools in Kenya; find a school by name; school database Kenya; Kenya school list; all schools in Kenya | `/schools` | Searchable, crawlable listing results, working filters, accurate result counts, descriptive internal links and pagination if the catalogue grows. |
| P1 | school name + Kenya; [school name] location; [school name] fees; [school name] admissions; [school name] photos; [school name] contact | `/school/{slug}` | One stable, useful profile per real institution; unique facts, locality, photos where permission exists, map search, official links and update/source notes. |
| P1 | schools in [county]; primary schools in [county]; secondary schools in [county] | `/schools-in-{county-slug}` | Real schools in that county, county-specific introduction, filters, useful profile links and no empty/near-empty index pages. |

## 1A. Brand, spelling and directory-intent variations

Track these as separate query variants in Search Console while keeping one canonical brand and domain:

- Kenyanschools; Kenyan Schools; Kenya Schools; Kenyanschools.co.ke; Kenyan schools directory; Kenya schools directory; Kenya school finder; school finder Kenya; school search Kenya; Kenya school database; Kenya school register; schools database Kenya.
- schools in Kenya online; find a school in Kenya; school list Kenya; list of Kenyan schools; all Kenyan schools; all schools in Kenya; schools by county; schools by town; schools near me.
- Kenyan school profiles; school contacts Kenya; school locations Kenya; school photos Kenya; school map Kenya; Kenya school map; map of schools in Kenya.

Do not create separate near-duplicate pages for spelling variations. These phrases should reinforce the homepage, directory hub and relevant profile pages through natural wording.

## 2. Education level and school-type clusters

| Search intent | Phrase family | Landing page / route |
|---|---|---|
| Early years | nursery schools in Kenya; nursery schools in Nairobi; pre-primary schools in Kenya; ECDE centres in Kenya; kindergarten schools in Kenya; preschools near me | `/schools` with level/location filters; county or town page only when there are enough real records. |
| Primary | primary schools in Kenya; primary schools in Nairobi; private primary schools in Kenya; public primary schools in Kenya; best primary schools in [county] | `/directory/school` and populated county/category pages. |
| Junior school | junior schools in Kenya; junior secondary schools in Kenya; junior schools in [county]; CBC junior schools | `/directory/school` with level filter and a future guide explaining the current structure, using official sources. |
| Secondary / high school | secondary schools in Kenya; high schools in Kenya; secondary schools in Nairobi; public secondary schools in Kenya; private secondary schools in Kenya | `/directory/school` and populated county/category pages. |
| Senior school / CBC | senior schools in Kenya; senior schools list in Kenya; senior schools by county; CBC senior schools; C1 schools in Kenya; C2 schools in Kenya; C3 schools in Kenya; C4 schools in Kenya; senior school clusters; senior school KNEC code | School directory pages and a sourced senior-school guide. Do not label the existing C1 import as the complete national senior-school list. |
| National / extra-county | national schools in Kenya; list of national schools in Kenya; best national schools in Kenya; extra-county schools in Kenya; county schools in Kenya; sub-county schools in Kenya | A source-based guide plus school profiles and filtered directory pages. Make classification and source date explicit. |
| Boarding / day | boarding schools in Kenya; boarding schools in [county]; girls boarding schools in Kenya; boys boarding schools in Kenya; mixed boarding schools; day schools in Kenya; day and boarding schools | Populated `/boarding-schools-in-{county-slug}` pages and school profiles. |
| Ownership | private schools in Kenya; public schools in Kenya; private schools in Nairobi; public schools in Nairobi; private primary schools in Kiambu; public secondary schools in [county] | `/private-schools-in-{county-slug}` and `/public-schools-in-{county-slug}` when there are enough genuine records. |
| Specialised | international schools in Kenya; special-needs schools in Kenya; schools for learners with disabilities; girls schools in Kenya; boys schools in Kenya | Create dedicated landing pages only when the data can support accurate filtering and meaningful explanations. |

## 3. County and town coverage

The site should make the 47 counties discoverable by name. The following are the county entities to use consistently in the directory, metadata, breadcrumbs, filters and internal links:

Baringo, Bomet, Bungoma, Busia, Elgeyo-Marakwet, Embu, Garissa, Homa Bay, Isiolo, Kajiado, Kakamega, Kericho, Kiambu, Kilifi, Kirinyaga, Kisii, Kisumu, Kitui, Kwale, Laikipia, Lamu, Machakos, Makueni, Mandera, Marsabit, Meru, Migori, Mombasa, Murang'a, Nairobi, Nakuru, Nandi, Narok, Nyamira, Nyandarua, Nyeri, Samburu, Siaya, Taita-Taveta, Tana River, Tharaka-Nithi, Trans Nzoia, Turkana, Uasin Gishu, Vihiga, Wajir and West Pokot.

Town and city phrase families worth tracking include: Nairobi, Mombasa, Kisumu, Nakuru, Eldoret, Thika, Ruiru, Kiambu, Juja, Kitengela, Machakos, Nyeri, Meru, Kakamega, Bungoma, Naivasha, Nanyuki, Embu, Garissa, Malindi and Kilifi. Build a town page only when the catalogue has enough real institutions and a useful local description; do not publish 47 × dozens of empty keyword permutations.

Current route convention:
- General county school page: `/schools-in-{county-slug}`
- Private schools: `/private-schools-in-{county-slug}`
- Public schools: `/public-schools-in-{county-slug}`
- Boarding schools: `/boarding-schools-in-{county-slug}`
- A school profile: `/school/{stable-school-slug}`

## 4. Fees, admissions, results and school-calendar searches

These are valuable research-intent queries, but they require dated, reliable content rather than invented facts:

- school fees in Kenya; primary school fees in Kenya; secondary school fees in Kenya; boarding school fees in Kenya; private school fees in Nairobi
- school admissions in Kenya; school admission requirements; how to choose a school in Kenya; school transfer requirements; school contacts in Kenya
- KCSE results by school; best KCSE schools in Kenya; top 100 schools in Kenya; top 20 schools in Kenya; top 10 private schools in Kenya; best public schools in Kenya; best national schools in Kenya
- Kenyan schools opening dates; Kenyan schools closing dates; when are Kenyan schools closing; Kenya school calendar 2027; school term dates in Kenya; school opening dates 2027

Publish a guide only when its dates, source, scope and methodology can be stated. For rankings, publish the year, examination/source data, inclusion rules and limitations. Do not imply that a paid listing is an academic ranking. For term dates, use the current Ministry of Education calendar and revise the page whenever the calendar changes.

Suggested guide URLs once the editorial content is ready:
- `/guides/school-term-dates-kenya`
- `/guides/senior-schools-in-kenya`
- `/guides/national-schools-in-kenya`
- `/guides/understanding-school-fees-in-kenya`
- `/guides/how-to-choose-a-school-in-kenya`

These guide routes should not be published as empty placeholders. Add them only when the content is researched, sourced and kept current.

## 5. Maps and location-intent keywords

| Search phrases | Page / experience |
|---|---|
| schools map Kenya; map of schools in Kenya; schools by location; schools near me; schools near [town]; primary schools near me; secondary schools near me | `/map` plus each institution profile's location section. |
| schools in Nairobi map; schools in Kiambu map; boarding schools near [town] | Map filters and populated county pages. Keep filtered query URLs out of the index unless a filter has a genuinely distinct, useful landing page. |
| [school name] map; [school name] directions; [school name] location | Institution profile with map, directions link, locality and clear indication whether its pin is exact or only a map search. |

Only plot a precise pin when latitude and longitude are actually recorded and reviewed. A town-centre or county-centre point must never be presented as the school's exact gate location. Build coordinate coverage county by county: invite institutions to claim their profile and submit a Google Maps pin, verify the point against the school address or official website, and retain a source/date/accuracy field. Display approximate town/county-area markers as a separate visual class only if they are clearly labelled as area estimates. Do not silently mix those with confirmed campus pins.

## 6. Colleges, TVET and universities

- colleges in Kenya; colleges in Nairobi; public colleges in Kenya; private colleges in Kenya
- TVET colleges in Kenya; technical colleges in Kenya; vocational training centres in Kenya; best TVET colleges in Kenya; TVET courses in Kenya
- universities in Kenya; public universities in Kenya; private universities in Kenya; universities in Nairobi; universities by county; university courses in Kenya
- [course] colleges in Kenya; nursing colleges in Kenya; ICT colleges in Kenya; hospitality colleges in Kenya; engineering colleges in Kenya

Use `/directory/college` and `/directory/university` as the indexable category hubs. Course-specific pages should be created only when there is reliable programme data and enough institutions to compare.

## 7. Image-search keyword clusters

Images should be useful, genuine and relevant to the institution page that hosts them. Search phrases to cover naturally through image captions, nearby page text and descriptive filenames include:

- [school name] campus; [school name] school buildings; [school name] classrooms; [school name] school facilities
- [school name] students; [school name] sports ground; [school name] library; [school name] laboratories
- Kenyan school photos; pictures of schools in Kenya; Kenya school images; primary school in [town] Kenya; secondary school in [county] Kenya; boarding school campus in Kenya; university campus in [town]
- college campus in Kenya; TVET college workshop; university buildings in Kenya

Image rules: use original or permission-cleared photos; use an HTML `<img>` with a descriptive, contextual `alt`; keep the image near the matching institution name and locality; provide captions/credits where required; compress large files; use stable image URLs; and include crawlable image URLs in the XML image sitemap. Never use one generic stock photo as if it depicts every school. Never fill `alt` text with a list of keywords.

## 8. School-owner and commercial searches

- list my school online; add my school to a directory; register a school online; advertise my school in Kenya; school advertising Kenya; promote a school in Kenya
- school website design Kenya; school website development Kenya; school portal Kenya; school management portal Kenya; school website with admissions and gallery

Primary pages: `/advertise` and `/school-portal`. Clearly distinguish paid advertising from verified information and academic quality.

## 9. Student accommodation and campus searches

- student accommodation in Kenya; student hostels in Nairobi; hostels near [university]; student accommodation near campus; rentals near universities; campus accommodation Kenya

Primary page: `/campus-living`. Build university/town-specific landing pages only when there are genuine accommodation listings and useful location information.

## 10. Page-level SEO rules

1. Each school/institution needs one permanent, descriptive URL, a unique title and a useful description written from actual profile data.
2. The homepage should target the broad national directory intent. Category pages target broad level/type intent. County pages target county intent. Institution profiles target the exact institution name and its verified details. Do not make all pages compete for the same phrase.
3. Keep search/filter combinations `noindex,follow` unless a particular combination becomes a useful, curated landing page with unique content. Use a self-consistent canonical URL.
4. Do not index pages with fewer than three meaningful institution results; expand that threshold if a page still has almost no unique information.
5. Use internal links from the homepage to search, the map, counties and main categories; link from county pages to relevant institution profiles and related counties; link back to county/category pages from profiles.
6. Use the actual domain consistently: `https://kenyanschools.co.ke/`. Redirect HTTP, `www`, alternate hosts and old Render URLs to one HTTPS canonical host, and ensure canonical tags and sitemap URLs use that same host.
7. Provide `WebSite` structured data on the homepage and appropriate education-organisation, breadcrumb and location data on profiles. Mark up only information visible on the page.
8. Keep the XML sitemap current and include relevant image URLs. Submit it in Search Console and inspect important pages individually.
9. Don't use the `meta keywords` tag as a ranking tactic. Put relevant phrases naturally in titles, headings, page copy, labels, captions and internal link text.
10. Do not create copied, scraped or mass-generated county/town pages that only swap place names. Every indexable landing page must answer a real user need.

## 11. Keyword validation and reporting

Record a baseline before making SEO changes. In Search Console, verify the domain property and monitor:
- Queries: `kenyan schools`, `schools in Kenya`, `Kenya schools`, `schools directory Kenya`, plus level/type/county/school-name phrases.
- Pages: homepage, `/schools`, each category hub, county/category pages, school profiles, `/map` and image landing pages.
- Metrics: impressions, clicks, CTR, average position, indexed pages, excluded pages, crawl errors and image-search performance where available.
- Segment performance by device and country; review weekly for the first month and monthly thereafter.

Search-volume status: **not independently measured in this document**. The supplied Google related-search phrases are included as observed query ideas; all other phrases are a target/expansion list to validate in Search Console and Keyword Planner.

## 12. County, constituency, sub-county and town landing pages (Release 32)

New locality landing routes are generated only from current published institution records. A locality page remains `noindex` until at least three matching records are available, and the sitemap includes only county-scoped locality pages with at least three records. The count is a quality threshold, not a claim that all institutions in that locality are listed.

- County directory: `/schools-in-{county-slug}`
- Pre-primary / nursery schools: `/pre-primary-schools-in-{county-slug}`
- Primary schools: `/primary-schools-in-{county-slug}`
- Junior schools: `/junior-schools-in-{county-slug}`
- Secondary schools: `/secondary-schools-in-{county-slug}`
- Senior / Grade 10 schools: `/senior-schools-in-{county-slug}`
- Private, public and boarding schools: `/private-schools-in-{county-slug}`, `/public-schools-in-{county-slug}`, `/boarding-schools-in-{county-slug}`
- Constituency: `/schools-in-constituency/{county-slug}/{constituency-slug}`
- Sub-county: `/schools-in-sub-county/{county-slug}/{sub-county-slug}`
- Town/locality: `/schools-in-town/{county-slug}/{town-slug}`
- Colleges / TVET: `/colleges-in-{county-slug}`
- Universities / campuses: `/universities-in-{county-slug}`
- Senior-school cluster: `/c1-senior-schools-in-{county-slug}` through `/c4-senior-schools-in-{county-slug}`

The database fields for sub-county and constituency are additive. Existing records remain valid and retain their existing IDs. The new location columns are blank until an administrator or authorised import supplies a verified locality. Do not fill these fields by guessing from the town name.

## 13. Study-abroad and international search coverage (Release 32)

Dedicated guide routes:
- `/study-abroad-for-kenyans`
- `/scholarships-for-kenyan-students`
- `/study-abroad-courses`
- `/study-abroad-universities`
- `/opportunities-abroad/map`

Target query families include: study abroad for Kenyans; study abroad from Kenya; scholarships for Kenyan students; fully funded scholarships for Kenyans; undergraduate scholarships abroad; masters scholarships for Kenyans; PhD scholarships for Kenyans; study in Canada/UK/USA/Germany/Australia from Kenya; universities abroad accepting Kenyan students; overseas university courses; international student admissions; student visa requirements; tuition and living costs; international exchange programmes; graduate internships abroad; international jobs for Kenyans; overseas employment opportunities; and country-specific scholarship deadlines.

These are query themes, not verified search-volume claims. Each guide links to national education portals, scholarship providers or government information. Individual public offers remain unpublished until manually verified, and expired opportunities should not be presented as current.

## 14. Do not create keyword pages without evidence

A query phrase should be served by the most relevant existing landing page unless a new page offers materially distinct information. The site must not create an indexable page for every spelling, county, constituency, course or keyword permutation. Local pages require enough current directory records; programme and scholarship pages require actual provider data, eligibility, source links and update dates. Use Search Console query data to decide which content deserves expansion.

## 15. National education search coverage — Release 32

The directory should satisfy genuine Kenyan search intent without generating empty county or locality pages. The live search route `/schools` supports institution name, county, sub-county, constituency, town, ownership, education level, accommodation, gender, curriculum and C1–C4 cluster terms.

### National school-intent families

- Core: schools in Kenya; Kenya schools directory; list of schools in Kenya; find a school in Kenya; school search Kenya; school locations Kenya.
- Level: primary schools in Kenya; junior schools in Kenya; secondary schools in Kenya; senior schools in Kenya; Grade 10 schools in Kenya; CBC schools in Kenya.
- Type: public schools in Kenya; private schools in Kenya; boarding schools in Kenya; day schools in Kenya; boys schools in Kenya; girls schools in Kenya; mixed schools in Kenya; international schools in Kenya.
- Senior school: C1 senior schools in Kenya; C2 senior schools in Kenya; C3 senior schools in Kenya; C4 senior schools in Kenya; C1/C2/C3/C4 schools by county.
- Location: schools in [county]; schools in [constituency], [county]; schools in [sub-county], [county]; schools in [town], [county]. These URLs are generated only where the corresponding location is recorded and at least three published school records support a useful page.
- Shule searches: shule za Kenya; shule katika [kaunti]; shule za msingi [county]; shule za upili [county]. County Swahili landing pages remain separate from English pages and must not be mechanically translated into thin duplicates.

### County expansion

The county directory is the parent page. It links to its real towns, recorded constituencies and recorded sub-counties, as well as eligible primary, junior, secondary, senior, private, public and boarding categories. Each location page uses a county-scoped canonical URL, for example `/schools-in-constituency/<county>/<constituency>` and `/schools-in-sub-county/<county>/<sub-county>`.

Do not infer constituency membership from a sub-county name. Constituency and sub-county boundaries do not always align one-to-one. Populate `schools.constituency` only from an authoritative or verified source, and preserve source provenance.

### National source hierarchy and provenance

1. Ministry of Education / KNBS school census material is useful for official county, constituency and sub-county aggregates, but aggregate counts are not a substitute for an institution-level register.
2. TVETA's current accredited-institutions register is the preferred official starting point for TVET status and institution names.
3. The Commission for University Education's approved university and programme registers are the preferred sources for university recognition and programme status.
4. Institution-owned sites and direct institution confirmation are preferred for current addresses, admissions contacts, courses and campus details.
5. Open datasets may be used only after checking their licence, age, coverage and field definitions. The World Bank Kenya Schools dataset is historical and licensed CC BY 4.0; it is a baseline, not a live 2026 register.

Every bulk-imported record should retain its source, source publication/update date and review status. Do not claim that national census coverage totals are the number of individual live profiles in Kenya Schools. Never copy competitors' databases or present a source's unverified record as an institution-confirmed profile.

## 16. Search Console measurement

`/admin/search-performance` reads the verified Search Console property after the administrator connects the official API. Saved snapshots allow comparison of rolling 28-day clicks, impressions, CTR and average position. Query and landing-page tables help identify which terms and pages attract searches. Sitemap submitted/indexed figures and individual URL inspection are distinct diagnostics; neither should be presented as a complete site-wide index count.

Application-interest counts shown alongside Search Console reports are site submissions during the same dates from all acquisition channels. They are not Google-attributed conversions. A future attribution improvement may store consent-aware UTM / landing-page source information, but must not label unknown sources as organic search.

### Additional global opportunity query groups

- Study abroad: study abroad from Kenya; study abroad for Kenyan students; how to study abroad from Kenya; international universities accepting Kenyan students.
- Scholarships: scholarships for Kenyan students; fully funded scholarships for Kenyans; undergraduate scholarships abroad; masters scholarships for Kenyans; PhD scholarships for Kenyan students; scholarship deadlines 2027.
- Country intent: study in Canada from Kenya; study in UK from Kenya; study in Germany from Kenya; study in Australia from Kenya; study in USA from Kenya; study in Ireland from Kenya; study in Europe from Kenya.
- Programme intent: international degree programmes; undergraduate courses abroad; masters courses abroad; diploma programmes abroad; foundation programmes; exchange programmes; university admission requirements for Kenyan students.
- Employment: jobs abroad for Kenyans; international jobs with visa sponsorship; overseas graduate programmes; international internships; skilled worker opportunities. Only current and verifiable openings should be indexed as opportunities; broad evergreen guides should be separately useful and clearly labelled.


### Additional Kenyan education query variants

- Early years: nursery schools in Kenya; pre-primary schools in Kenya; ECD centres in [county]; kindergarten in [town].
- Day-to-day parent searches: schools near me; schools around [town]; affordable schools in [county]; boarding schools near [town]; school contacts in [county]. These should resolve to the directory search/map or an evidence-backed locality page, not invented proximity claims.
- Curriculum and transitions: CBC schools in [county]; junior schools in [town]; senior school selection; Grade 10 placement information; C1/C2/C3/C4 schools in [county].
- Institution types: public primary schools; private primary schools; public secondary schools; private secondary schools; international schools; special-needs schools. Create a separate landing page only where the current records and filters support a distinct, useful result.
- Area modifiers: every county, constituency, sub-county and town recorded in verified profiles should feed the directory's search matching and its parent locality page. Never generate a page solely from an unverified place-name keyword.

Search-abroad variants to monitor include: study abroad after KCSE; study abroad after diploma; undergraduate scholarships for Kenyans; masters scholarships for Kenyans; PhD scholarships for Kenyans; study in [country] from Kenya; universities accepting KCSE; international internships for Kenyans; graduate trainee programmes abroad; overseas jobs with visa sponsorship. These remain target themes until Search Console confirms real query demand.

## Release 33 additions: hyperlocal, curriculum and fees intent

The current application routes support these additional query families without creating a parallel URL system:

| Search phrase family | Existing route pattern | Indexing rule |
|---|---|---|
| IGCSE schools in [county] / Kenya | `/igcse-schools-in-{county}` and `/igcse-schools-in-kenya` | At least three currently published matching profiles; curriculum must be recorded in the profile. |
| IB schools in [county] / Kenya | `/ib-schools-in-{county}` and `/ib-schools-in-kenya` | At least three currently published matching profiles; matching looks for IB / International Baccalaureate wording rather than incidental `ib` letter sequences. |
| Cambridge schools in [county] / Kenya | `/cambridge-schools-in-{county}` and `/cambridge-schools-in-kenya` | At least three currently published matching profiles. |
| British curriculum schools in [county] / Kenya | `/british-schools-in-{county}` and `/british-schools-in-kenya` | At least three currently published matching profiles. |
| Schools in [town / estate] | `/schools-in-town/{county}/{town}` | Town / estate must exist in published profiles and the page must have at least three matching records to be indexed. |
| Schools in [sub-county] | `/schools-in-sub-county/{county}/{sub-county}` | At least three published matching profiles. |
| Schools in [constituency] | `/schools-in-constituency/{county}/{constituency}` | At least three published matching profiles. |
| [School name] fees / fee structure / admissions | `/school/{slug}#fees-admissions` | Use only fee values that have an explicit period and source/update context; never invent a fee. |
| Affordable schools in [place] / within [budget] | `/schools` or `/find-school` with maximum fee and fee period filters | User supplies budget and period. Do not publish a generic “affordable” ranking without a disclosed, defensible threshold and comparable fee data. |

Kilimani, Karen, Lavington, Ruaka, Syokimau and similar estate names should enter the locality directory only when an institution record is genuinely located there. The `town` field can hold a town, suburb or estate where that is the best verified locality; do not infer a school's estate from a bus route or a broad postal address.

A three-record minimum is a conservative site publishing rule, not a documented Google ranking signal. It does not by itself make a page useful: the page still needs accurate locality details, real matching institutions, helpful filters and unique information. Do not create thousands of empty combinations just to increase URL count.
