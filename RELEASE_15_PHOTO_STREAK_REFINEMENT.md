# Release 15 — Photo streak refinement

Release 15 is a focused visual/content correction layered on Release 14. It is not a redesign and does not remove or restructure the Release 14 admin, inbox, ad studio, owner workspace, SEO, senior-school, international directory, or other site features.

## Changes

1. Preserves the original homepage photo streak as the first photo section. Newly added showcase profiles no longer get mixed into that first six-card selection.
2. Extends the seven-card campus continuation to twelve photo cards with five additional campus images. Four are newly added institution profiles; the fifth upgrades the existing St. Paul's University profile with an accurately captioned Nairobi Campus building photo:
   - Machakos University
   - KCA University
   - Aga Khan Academy Mombasa
   - St. Paul's University Nairobi Campus (Church House building)
   - Technical University of Kenya
3. Places the 12-card campus continuation directly below the original photo streak.
4. Replaces the Mount Kenya University Nakuru branch default image with a Thika Main Campus photo.
5. Replaces the Pwani University grounds default with its main gate photo.
6. Removes outbound school-website links from the public home showcase and school profile contact area. Internal Kenya Schools profile links and owner/admin website fields remain.
7. Keeps Kenya Utalii College, Potterhouse School, SABIS International School – Runda and Chuka University as profile entries rather than inserting weak, unrelated or signage-only images. The St. Paul's image is specifically its Nairobi Campus at Church House, not the Limuru main campus.

## Preservation safeguards

- No SQLite database is included.
- No upload files or image binaries are included.
- Existing user-uploaded covers and galleries are preserved.
- Only the exact two known Release 14 default image URLs for MKU and Pwani are migrated to their corrected Commons photos.
- All other Release 14 files and functionality remain unchanged in this overlay.

See `PHOTO_SOURCES.md` for source and licence details.
