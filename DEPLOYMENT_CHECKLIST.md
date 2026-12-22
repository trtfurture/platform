# Deployment checklist

- [ ] Download SQLite backup from Admin.
- [ ] Download full JSON backup from Admin.
- [ ] Extract this ZIP.
- [ ] Copy all files and folders into the existing GitHub repository root.
- [ ] Allow matching files to be replaced; do not delete unrelated project files.
- [ ] Commit and push to the existing Render-connected branch.
- [ ] Wait for Render deployment to finish.
- [ ] In Admin → Contact & payment settings, set the official Kenya Schools WhatsApp inbox number (Kenyan format: 2547XXXXXXXX, no leading plus or zero).
- [ ] Confirm the floating WhatsApp button opens the correct inbox on desktop and phone.
- [ ] Submit a test Contact form and confirm it saves to Admin inbox and opens a prefilled WhatsApp chat.
- [ ] Test one school profile: its WhatsApp link must open that school's own number, not the directory support inbox.
- [ ] Check /sitemap.xml and /map after deployment.
- [ ] Inspect key URLs in Google Search Console and request indexing where appropriate.

Do not upload this ZIP as a single file. Do not replace the live SQLite database.
