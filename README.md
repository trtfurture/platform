# Kenya Schools

Kenya Schools is an education discovery directory for schools, colleges, TVET institutions and universities in Kenya. The production deployment in this repository uses the Flask application (`app.py`), Jinja templates, and assets in `static/`.

## Deploy to Render

The supplied `render.yaml` configures the Python service and a persistent disk at `/var/data`. The start command is defined in `Procfile`:

```bash
gunicorn app:app --workers 1 --threads 8 --timeout 120
```

Install dependencies with `pip install -r requirements.txt`. Keep the persistent disk attached so the SQLite database, session-signing key, uploaded images and backups survive restarts and deployments. Back up the live database before replacing project files.

Required Render environment variables include `ADMIN_USERNAME` and `ADMIN_PASSWORD`. Keep `CANONICAL_SITE_URL` set to `https://kenyanschools.co.ke`.

## Portals by Toror integration

Kenya Schools links school owners and institutions to the separate Portals by Toror commercial service site. `PORTALS_SITE_URL` defaults to `https://portal.kenyanschools.co.ke` and is set in `render.yaml`. Its school portal landing page is `/school-portals`. The links include referral UTM tags so the Portals site can distinguish traffic from the Kenya Schools homepage, header, footer, profile pages and estimator page.

The existing `/school-portal` estimator, request submission, private request tracking and administrator workflows remain available on Kenya Schools. The new external links do not alter existing records or payment handling.

## SEO and site ownership

- `CANONICAL_SITE_URL` remains `https://kenyanschools.co.ke`; the Portals subdomain is not used for Kenya Schools canonical tags.
- `/sitemap.xml`, `/robots.txt` and `/llms.txt` remain served by the Flask application.
- The site footer and relevant institution-owner areas link to the Portals service.
- Directory profile information remains subject to its existing verification and correction workflows.

Search indexing and ranking are determined by search engines; a code update cannot guarantee a particular position. After deployment, inspect the homepage, a school profile, `/school-portal`, `/llms.txt`, `/robots.txt` and `/sitemap.xml`, then submit the sitemap and inspect key URLs in Google Search Console.

## Quick checks

```bash
python -m py_compile app.py
```

Run the app with the supplied Procfile or Render configuration.
