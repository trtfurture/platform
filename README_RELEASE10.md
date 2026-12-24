KENYA SCHOOLS RELEASE 10 - RESTORE HOMEPAGE CAMPUS PHOTOGRAPHS

This is a one-file, non-destructive patch for the existing Release 09 project.

Copy templates/home.html into the existing project, replacing the current
 templates/home.html, then commit and deploy. No database upload or database
 restore is required. The patch restores the existing photo_featured section
 that was present in the original uploaded project but omitted in the later
 homepage template. It uses the existing photo_featured data already supplied
 by app.py and the existing school-card template.

No database schema, school rows, photo URLs, uploaded images, admin settings,
advertising records, sessions, or production data are changed.
