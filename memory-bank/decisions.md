# Decisions

2026-11-03: Preserve TrackFlow already chosen in company-choice.md; do not restart company selection. Use the current official English briefing verbatim as BRIEFING.md, keeping older CONTEXT.md to avoid an unrelated rewrite. The official source itself names Thomas Harry in its introduction and Thomas Espinoza in the executive section; record the inconsistency rather than invent a resolution. This coursework proposal does not connect to actual warehouse systems.

2026-12-07: The Backoffice API stores credentials and profiles in separate
TinyDB tables in one account file so the two records can be created or deleted
together. JWT subjects use stable account UUIDs. Supplier access requires an
active account and the incident export also checks report ownership. The API
uses bearer tokens for identity. The existing incident cookie only selects a
report within that authenticated user's browser session.

- Centralized Incident Manager extends the existing FastAPI/TinyDB Backoffice. A separate incident JSON file follows the supplier/account isolation pattern; run the historical seed with the API worker stopped. The source CSV ID is used to derive a stable UUID and is not saved as an incident field. Preserve the historical analyzer contract and authentication policy.
