# SCHOOLS Render deployment checklist

- [ ] Replace the code in the existing GitHub repository and push to the connected branch.
- [ ] Confirm the service is on a paid plan that supports its `/var/data` persistent disk; the original Render spec uses Starter + a 1 GB disk. Free Render services cannot retain SQLite/uploads across spin-down or redeploy.
- [ ] Confirm Python runtime, `pip install -r requirements.txt`, and `gunicorn app:app --workers 1 --threads 8 --timeout 120`.
- [ ] Supply `ADMIN_USERNAME` and `ADMIN_PASSWORD`; set `CANONICAL_SITE_URL=https://kenyanschools.co.ke` (also declared in `render.yaml`).
- [ ] Wait for `/healthz` to report `ok: true`.
- [ ] Verify Private schools, Public schools, Colleges & TVET, and Universities separately.
- [ ] Test county and directory filters.
- [ ] Open an existing school profile and confirm its existing gallery, video link and website link.
- [ ] Confirm photo attribution appears and no generic `school-hero.webp` photo is present; see `PHOTO_SOURCES.md`.
- [ ] Open `/advertise#packages` and verify Standard is free, VIP is KES 3,000 / 5,500 / 7,500 and VVIP is KES 6,000 / 11,000 / 15,000 for 30 / 60 / 90 days.
- [ ] Test the live price preview by switching between Standard, VIP and VVIP and changing the duration.
- [ ] Test a six-photo JPG/PNG/WebP institution submission.
- [ ] Test parent enquiry, campus accommodation submission and school-portal sales enquiry.
- [ ] Sign in to `/admin/login`; test moderation, trust status, VIP/VVIP controls and renewal.
- [ ] Download an admin SQLite backup and confirm audit/error information.
- [ ] Check `/sitemap.xml`, `/robots.txt`, `/map`, PWA manifest and offline fallback. Confirm thin filtered pages are `noindex` and omitted from the sitemap.
- [ ] Confirm `http://`, `www`, and the Render hostname redirect to `https://kenyanschools.co.ke`; canonical tags, sitemap, Open Graph URLs and QR destinations must use only the custom domain.

- [ ] After deploying the referral update, open `/invite-and-earn`, register a test partner with a test mobile number and save the one-time private dashboard URL. Test a referral in a separate browser/device using the generated `/r/<code>` link.
- [ ] Submit a test school through `/advertise`, request VIP/VVIP, confirm that the admin payment record is linked to the correct referral, and test the manual payment status flow using a clearly identified test record. Do not pay a real reward during testing.
- [ ] In production, verify the exact package amount and advert payment in the business M-PESA account before marking it paid; the admin ledger must reject an amount that differs from the selected tariff. Once the seven-day clearance has passed, send the reward manually and record the M-PESA transaction reference in `/admin` → Invite & earn.
- [ ] The lowest paid package is KES 3,000, leaving KES 2,000 after the KES 1,000 referral reward before operating costs and applicable taxes. Confirm the final tax and margin treatment before publicly scaling partner payouts.


## December 2026 follow-up checks

- [ ] Open `https://kenyanschools.co.ke/robots.txt` and verify HTTP 200, `Allow: /`, `Disallow: /admin`, and the canonical sitemap URL. Check the full response, not only the browser page.
- [ ] In Search Console, inspect the exact URL reported as “Indexed, though blocked by robots.txt”; use the live robots test and confirm the affected path is allowed. If not, inspect Cloudflare/WAF and host-level rules.
- [ ] Open `/map` and confirm county reference markers are visually distinct from school campus coordinates, with the approximate-location disclaimer visible. Confirm exact school pins open the correct profile.
- [ ] Confirm `/shule-za-kenya` and populated `/shule-za-{county}` pages render server-side school results and use canonical URLs. Thin pages should retain `noindex,follow`.
- [ ] Confirm the homepage county links show real profile counts and open the matching county directory.
- [ ] Validate the updated CollectionPage, ItemList and BreadcrumbList JSON-LD on `/schools`, `/schools-in-nairobi`, `/shule-za-kenya`, `/map` and a school profile.
- [ ] Submit `/sitemap.xml` again in Search Console after the deployment. Do not upload or replace the production SQLite database for this code-only patch.


## December 22, 2026 — direct contacts, reviews and sitemap reliability

- [ ] Before deployment, download both SQLite and full JSON backups from Admin. Keep the production database and uploads on the existing persistent disk; do not upload a replacement DB for this patch.
- [ ] Confirm the Flask/Gunicorn service is the active Render service (`gunicorn app:app --workers 1 --threads 8 --timeout 120`).
- [ ] Open Admin → Institution management → Edit profile for a test school and enter only institution-authorised public phone, WhatsApp, email and official website details. Confirm private listing-owner contact details are not used as public contacts.
- [ ] Open the test school profile and check Call, WhatsApp, Email and Visit official website links. Confirm WhatsApp opens a pre-filled chat and the Gmail button opens a pre-addressed compose window; the alternate `mailto:` link should open another email app. Neither message is sent by Kenya Schools.
- [ ] In Admin → Contact & payment settings, confirm the directory support email is `tororinnovations@gmail.com` or change it to the preferred support inbox. This is not a school admissions email.
- [ ] Submit a normal review and confirm it appears publicly without manual approval. Submit an exact repeat and confirm it is blocked; submit a URL-containing test review and confirm it is held pending.
- [ ] In Admin → Ratings & reviews, hide a public test review and restore it. Confirm the public count changes accordingly.
- [ ] On first deployment, check whether the one-time exact-duplicate cleanup hid repeated copies of the same existing review. Restore any legitimate review that was hidden in error. No review rows should be deleted by this cleanup.
- [ ] Open `/sitemap.xml` several times and confirm it returns XML without adding `Cannot operate on a closed database` errors. Open `/robots.txt` and confirm public crawling is allowed and the admin path remains disallowed.
- [ ] Confirm unsupported POST requests to `/` return HTTP 405 without being logged as an application crash.
- [ ] Re-run `/healthz`, `/map`, `/shule-za-kenya`, `/schools` and a school-profile smoke test; re-submit the sitemap in Google Search Console.
