# Decisions

2026-11-03: Preserve TrackFlow already chosen in company-choice.md; do not restart company selection. Use the current official English briefing verbatim as BRIEFING.md, keeping older CONTEXT.md to avoid an unrelated rewrite. The official source itself names Thomas Harry in its introduction and Thomas Espinoza in the executive section; record the inconsistency rather than invent a resolution. This coursework proposal does not connect to actual warehouse systems.

2026-12-07: The Backoffice API stores credentials and profiles in separate
TinyDB tables in one account file so the two records can be created or deleted
together. JWT subjects use stable account UUIDs. Supplier access requires an
active account and the incident export also checks report ownership. The API
uses bearer tokens for identity. The existing incident cookie only selects a
report within that authenticated user's browser session.

The Next.js app proxies the TrackFlow API and Backoffice to the browser origin. Its TrackFlow session stays separate from requests to the external 4Geeks tracker service.

Password recovery derives a separate signing key from the existing JWT secret, expires links after 30 minutes, and stores a single pending reset digest per account. TinyDB consumes the digest and updates the password hash in one transaction. Resend settings are loaded from the ignored API environment.
