# Apply Kenya Schools Release 11

1. Download and extract `KenyaSchools-release-11-tv-ad-studio-patch.zip`.
2. Copy the extracted folders/files into the root of your existing GitHub repository, preserving the folder structure and replacing matching source files.
3. Commit and push to the same branch connected to Render.
4. Keep your existing Render persistent disk, SQLite database, uploaded school photos, advert media, secrets and environment variables. Do not upload an old database as part of this code deployment.
5. After Render finishes deploying, sign in to Admin and open **Ad Studio**.
6. Create a campaign with one or more scenes, preview it, save it paused, check the public screen, then enable it.

The patch includes an additive SQLite migration for the campaign-scene table. It does not contain or replace your production database.

For full scope and limitations, read `RELEASE_11_TV_AD_STUDIO.md`.
