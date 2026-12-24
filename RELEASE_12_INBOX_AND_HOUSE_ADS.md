# Kenya Schools Release 12 — Inbox + First House Ad Campaigns

Built on Release 11. Additive changes only.

- Website-only replies post in the same tab and return to the matching inbox section (`/admin#inbox` or `/admin#messages`); no dispatch page is opened. Email/WhatsApp remain optional prepared drafts and are never auto-sent.
- Inbox conversation history uses incoming/outgoing chat bubbles. Themes: Classic, Chat (WhatsApp-inspired), Night. Choice is local to the admin browser.
- Seeds one Kenya Schools house campaign per screen only if that screen has no existing campaign. Three original SVG scenes per screen use fade/slide/cut transitions and 8–9 second timings. All lead to `/advertise#packages`.
- Artwork is vector typography/geometric design, not synthetic school/student photographs or fabricated institution claims. Campaigns can be edited/paused in Ad Studio.
- Existing school data, photos, uploads, messages, advertiser campaigns and media are not deleted or rewritten. Do not replace production SQLite or Render persistent disk. Back up live DB/uploads before deployment.
