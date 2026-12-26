# Upload — homepage institution showcase restoration

This is a targeted update to the existing Kenya Schools project. It restores a recognisable institution-first showcase while keeping the original site design, services, advertisements, directory, and existing card component.

1. Apply the changed files to the existing GitHub repository, preserving their paths.
2. Do not replace or upload a SQLite database from this ZIP. No database is included.
3. Keep the existing uploads directory and all user-uploaded institution photos.
4. The app updates only exact previous application-default photo URLs documented in `PHOTO_SOURCES.md`; user-selected covers and galleries are not overwritten.
5. The homepage sequence uses one continuous card grid below the existing search introduction: Mang'u, Alliance, KU, UON, SPU Limuru, Utalii, Strathmore, JKUAT and Mount Kenya University.
6. SPU's Limuru profile stays in the same sequence. No image from its official website is embedded because its page does not state a reusable photo licence. Supply an authorised image or permission to add it.
7. The photographs are loaded from their cited source hosts (primarily Wikimedia Commons); they are not cached into the ZIP. The runtime used to prepare this archive has no outbound download access, so I have not claimed to package local image copies.

The code has not been deployed to the live site. After deployment, inspect the homepage at desktop and mobile sizes, and confirm the image hosts are reachable. Do not overwrite your live SQLite database or uploads folder.
