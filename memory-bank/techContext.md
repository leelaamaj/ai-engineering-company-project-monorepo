# TrackFlow technical context

## Repository baseline

- [uis/website](../uis/website/README.md) contains the bilingual public website. It uses HTML, compiled Tailwind CSS, and vanilla JavaScript. The public homepage is served at `/`. The business inquiry form validates in the browser and simulates success locally. Its Playwright suite runs from the website directory. Follow the component README for setup and checks.
- [Shared types](../packages/shared/types/index.ts) live in `packages/shared`. Follow the [package layout](../packages/README.md) for new reusable contracts. The baseline has no root npm workspace runner.
- [AGENTS.md](../AGENTS.md), [the scoped rule](../.agents/rules/trackflow-boundaries.md), and [the fixture review skill](../.agents/skills/review-inventory-fixtures/SKILL.md) guide development sessions.

## Application placement

| Path | Purpose |
| --- | --- |
| `uis/website` | Public corporate site and public inquiry experience. Use the existing English and Spanish content structure for changes to the site. |
| `uis/backoffice` | Planned internal application with its own layout and `/` entry point. Warehouse operations screens belong here when implemented. See the [UI folder guide](../uis/README.md). |
| `services` | Backend APIs and workers, including the future inventory API and order intake. Follow the [service folder guide](../services/README.md) and the root repository's centralized FastAPI direction when backend work is in scope. |

Use `.agents/` for coding-agent rules and skills in this milestone. The monorepo's `agents/` and `skills/` are available for capabilities built as part of TrackFlow projects. Read the README for the relevant directory before adding product code.

## Integration constraints

The [briefing](../BRIEFING.md) describes two warehouse systems, a legacy ERP, and limited centralized monitoring. Keep warehouse identity explicit when testing cross-site stock. Use synthetic records for coursework and keep source field mappings explicit. Live WMS and ERP integrations, the inventory API, and automatic alerts are planned.
