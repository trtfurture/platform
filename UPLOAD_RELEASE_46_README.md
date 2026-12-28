# Kenya Schools — Release 46: Blue-Glass Footer & Dark Inner Pages

This is a selective styling patch for the existing Flask/GitHub project. Extract it at the repository root so the included file paths merge into the existing project. It does not replace the application or its data.

## Visual changes

- Replaces the previous black footer with a translucent University-of-Nairobi-inspired blue-glass finish, matched to the homepage header gradient.
- Adds a restrained moving premium-gold horizon line to the footer, consistent with the existing top navigation treatment.
- Applies the same blue-glass navigation to inner pages so the shared site chrome feels consistent.
- Changes non-homepage white page canvases, cards, panels, tables, forms and utility surfaces to a coordinated charcoal/near-black theme with readable cool-white text and muted secondary copy.
- Darkens global opportunities pages, admin workspaces, analytics panels, the screen recorder and Ad Studio chrome. The actual advertisement artwork/preview remains unchanged.
- Keeps the homepage's existing layout, Earth/Nairobi hero, ad placements and already-approved visual treatment intact; only its shared footer receives the blue-glass update.
- Preserves readable form controls, accessible focus outlines, success/error states and high-contrast action buttons.

## Files included

- `APP_RELEASE`
- `templates/partials/head.html`
- `static/css/site-premium-dark.css`
- `static/service-worker.js`
- `UPLOAD_RELEASE_46_README.md`

## Upload

1. Keep a backup of the current GitHub repository before deployment.
2. Extract this ZIP at the root of the existing repository. Do not create another `platform-main/` folder.
3. Review the four changed project files, commit and push them to the existing GitHub branch, then let the existing Render deployment run.
4. Hard-refresh the homepage and at least one inner page. Check the footer on both; visit the school directory, a school profile, an information/form page, Global Opportunities and Admin Ad Studio to confirm the dark surfaces and controls remain readable.
5. On mobile, open the navigation menu and inspect footer links and form fields. The new service-worker version clears the previous cached shell during activation.

## Scope and validation

No database tables, campaign data, school records, uploaded images/videos, user content, SEO metadata, environment variables or dependencies are changed. The homepage body content is explicitly excluded from the dark-page overrides. The ad artwork itself is not recoloured.

Static Python compilation, Jinja template parsing, CSS parsing and JavaScript syntax checks were run in the build workspace. No live Render deployment or real-browser visual inspection was performed in this turn.
