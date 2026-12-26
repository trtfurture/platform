# Release 29 — Guided Discovery & Search Identity

## Purpose
A focused product and discoverability upgrade built on the existing Release 28 project. Existing public design, database schema, advertisements, orders, accounts, institution records, linked services and admin workflows are preserved.

## Included
- New `/find-school` Guided School Finder using existing published institution profile fields.
- Transparent preference matching for institution type, county, ownership, level, accommodation, gender, curriculum, senior-school cluster and town/area.
- Result explanations distinguish matched preferences, profile differences and details that are not supplied.
- No paid AI API or external matching service is used. It is a deterministic, explainable matching helper, not an AI model or school quality ranking.
- Subtle entry links from the homepage search area and directory quick-discovery panel.
- Expanded About page that accurately explains current discovery, save/compare, map, community feedback, global opportunity and institution services.
- Updated Organization/WebSite and AboutPage JSON-LD, title/description metadata, sitemap inclusion and model-readable site guide.
- PWA cache version increased so the updated CSS is fetched.

## Safety and data handling
- No SQLite schema migration is required.
- No database file is included.
- No database rows are modified by the finder; it reads active published institution profiles only.
- No change to ad campaigns, ad playback, orders, payments, accounts, admin permissions or school directory records.
- Existing logo artwork and homepage visual identity are retained.

## Matching behaviour
The finder sorts profiles by the count of selected preferences that match the fields currently published on each profile. A profile with missing information is labelled as unconfirmed for that preference. Mismatches are not hidden and no match percentage is presented. The result is not an academic, safety or quality ranking. Visitors are prompted to verify fees, availability and programme details with the institution.

## Deployment
1. Unzip the changed-files package into the existing project root, preserving folders.
2. Commit and push the changed files.
3. Let the existing Render service deploy.
4. Open `/find-school` and test a few different preference combinations on desktop and mobile.
5. Confirm existing homepage ads, video playback, institution profile pages, administration and connected services remain present.

No database restore or replacement is needed for this release.
