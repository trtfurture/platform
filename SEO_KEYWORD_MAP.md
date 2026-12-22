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


## 12. Swahili discovery

Use natural Swahili language on `/shule-za-kenya` and populated `/shule-za-{county}` pages. Initial phrase families include: shule za Kenya; orodha ya shule Kenya; shule za msingi Kenya; shule za sekondari Kenya; shule za umma; shule za binafsi; shule za bweni; shule katika Nairobi; shule katika Kiambu; shule karibu na [mji]. Do not claim primary/junior coverage on a county page unless records of those levels actually exist. Keep Swahili descriptions helpful and concise; do not repeat keyword lists as page copy.

## 13. County map discovery

The `/map` landing page is intended for: ramani ya shule Kenya; shule kwa kaunti; shule zilizo karibu; school map Kenya; schools by county Kenya; schools in [county] map. County-seat reference markers are approximate discovery aids, not school pins. Only stored school latitude/longitude fields count as submitted campus coordinates. Never use an approximate county marker as a school's exact location, in directions, or as an institution's `GeoCoordinates` schema.
