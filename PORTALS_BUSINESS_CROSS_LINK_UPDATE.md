# Kenya Schools — Portals business cross-link update

This release connects the Kenya Schools education directory to the separate Portals by Toror Technology service website.

## What changed

- Added a clear school websites and portals link in the main navigation.
- Updated the homepage institution-services panel with a direct link to school portal packages and a secondary link to the existing Kenya Schools estimator.
- Added an owner-focused, contextual portal-services panel to individual institution profiles.
- Added links from the existing school portal estimator page to the dedicated Portals business site.
- Added footer links and AI-readable site-guide links.
- Added `PORTALS_SITE_URL` configuration, defaulting to `https://portal.kenyanschools.co.ke`.
- Preserved the existing portal estimator, portal request tracking, administrator controls, school directory, profile routes, canonical origin and sitemap behaviour.

## Render

`render.yaml` now includes `PORTALS_SITE_URL=https://portal.kenyanschools.co.ke`. The application also has this default, so the variable is not a new secret.

Keep `CANONICAL_SITE_URL=https://kenyanschools.co.ke`. Do not change Kenya Schools canonical URLs to the Portals subdomain.

## Verification

Run `python -m py_compile app.py`. The public pages to check after deployment are `/`, `/school-portal`, `/school/<a-published-school-slug>`, `/llms.txt`, `/sitemap.xml` and `/robots.txt`.
