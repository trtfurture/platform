# Kenyan Schools — Full source restoration

This is the Kenyan Schools Flask/GitHub project, not PataMahali.

## Included
- Complete `static/` directory (CSS, JavaScript, PWA files and image assets).
- Complete `templates/` directory and all template partials.
- `app.py`, `render.yaml`, `requirements.txt`, `Procfile`, and the original supporting project files.
- The latest December 22 Kenya Schools SEO/map/WhatsApp support changes.
- An additive admin inbox reply feature for existing and new messages.

## Replying to messages already received
After deployment, sign in to Admin:
- **Institution enquiries**: reply to parents/visitors who contacted a school profile.
- **School portal requests**: reply to portal enquiries.
- **Website inbox**: reply to messages sent through the Kenya Schools contact form.

Each message now has a reply box. Write a response and choose **Reply by email** or **Reply on WhatsApp**. The matching email composer or WhatsApp chat opens in a new tab with your reply prepared. You must press Send in that app; the website does not silently send messages. Prepared replies are logged in the admin dashboard as reply history.

The `message_replies` table is created automatically when the updated app starts. This is an additive migration: it does not replace or delete existing enquiries, contact messages, schools, accounts, uploads or the live SQLite database. The reply controls are attached to the original message IDs, so old messages remain replyable after deployment.

## Restore / upload
1. Download and extract `KenyanSchools-Full-Restored-Project-2026-12-22.zip`.
2. Copy the extracted project contents into the root of the existing Kenyan Schools GitHub repository, preserving the `static/` and `templates/` paths.
3. Allow the restored source files to replace matching files.
4. Keep the existing production SQLite database and uploaded media. Do not upload an empty database or delete the Render disk.
5. Commit and push to the branch connected to the `schoolskenya` Render service.

The included `render.yaml` uses the Python/Flask app, starts `gunicorn app:app --workers 1 --threads 8 --timeout 120`, and mounts the persistent disk at `/var/data`. Keep `ADMIN_USERNAME` and `ADMIN_PASSWORD` configured in Render. `CANONICAL_SITE_URL` is set to `https://kenyanschools.co.ke`.

## Validation
- `app.py` Python syntax was checked.
- All Jinja templates were parsed successfully.
- Full Flask/Render integration could not be run in this environment because the Flask runtime dependencies are not installed here.
