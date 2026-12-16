# Decisions

2026-11-03: Preserve TrackFlow already chosen in company-choice.md; do not restart company selection. Use the current official English briefing verbatim as BRIEFING.md, keeping older CONTEXT.md to avoid an unrelated rewrite. The official source itself names Thomas Harry in its introduction and Thomas Espinoza in the executive section; record the inconsistency rather than invent a resolution. This coursework proposal does not connect to actual warehouse systems.

2026-12-07: The Backoffice API stores credentials and profiles in separate
TinyDB tables in one account file so the two records can be created or deleted
together. JWT subjects use stable account UUIDs. Supplier access requires an
active account and the incident export also checks report ownership. The API
uses bearer tokens for identity. The existing incident cookie only selects a
report within that authenticated user's browser session.

- Milestone 5 keeps TinyDB authentication and uses SQLModel with PostgreSQL in the dedicated `trackflow_inventory` schema. The API projects stock per SKU and warehouse from entries and exits and acquires a PostgreSQL row lock before a movement can modify that balance.

- Milestone 5 inventory pages follow the established static Backoffice architecture and share the current TrackFlow bearer-token storage key. FastAPI serves the four pages and their API on the same origin by default.
