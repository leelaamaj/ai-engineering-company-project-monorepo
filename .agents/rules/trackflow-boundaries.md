# TrackFlow application and data boundaries

**Scope** — Always active for every task in the TrackFlow monorepo. Loaded from [AGENTS.md](../../AGENTS.md).

- Read the target README before placing code. Use `uis/website` for public pages, `uis/backoffice` for the internal application, and `services` for backend APIs and workers. Use `packages/` for shared contracts. See the [technical context](../../memory-bank/techContext.md).
- Keep development rules and skills under `.agents/`. Follow the template guidance in the company project folders for product capabilities.
- Use synthetic inventory rows, order emails, and contact data in examples and tests. Keep raw warehouse exports, customer records, and credentials out of the repository.
- Preserve the source warehouse when mapping inventory. Base any normalization or source attribution on an explicit mapping. The [briefing](../../BRIEFING.md) names two different inventory systems and leaves their source schemas and warehouse assignments unspecified.
