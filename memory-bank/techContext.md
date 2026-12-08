# TrackFlow technical context

## Repository baseline

- [uis/website](../uis/website/README.md) contains the bilingual public website. It uses HTML, compiled Tailwind CSS, and vanilla JavaScript. The public homepage is served at `/`. The business inquiry form validates in the browser and simulates success locally. Its Playwright suite runs from the website directory. Follow the component README for setup and checks.
- [Shared types](../packages/shared/types/index.ts) live in `packages/shared`. The [root npm workspace](../package.json) includes the shared package and Operations Lab. The public website and Talent Pipeline Tracker have their own package manifests and setup commands.
- [AGENTS.md](../AGENTS.md), [the scoped rule](../.agents/rules/trackflow-boundaries.md), and [the fixture review skill](../.agents/skills/review-inventory-fixtures/SKILL.md) guide development sessions.

## Application placement

| Path | Purpose |
| --- | --- |
| `uis/website` | Public corporate site and public inquiry experience. Use the existing English and Spanish content structure for changes to the site. |
| `uis/backoffice` | Static internal pages for Incident Analysis and Supplier Directory. Use the [Backoffice guide](../uis/backoffice/README.md) to open them through the sign-in origin. |
| `uis/talent-pipeline-tracker` | Next.js frontend for sign-in, profiles, password recovery, and candidate workflows. See the [tracker guide](../uis/talent-pipeline-tracker/README.md). |
| `services` | Central FastAPI service with authentication, profile, incident, and supplier routes. The inventory API and order intake are planned. See the [API guide](../services/api/README.md) for the locked uv setup and pip alternative. |

The static Backoffice and Next.js tracker share the [browser session client](../uis/backoffice/session-client.mjs). FastAPI serves it alongside the static pages, and Next.js bundles it with the tracker's typed API adapter. The separate 4Geeks tracker API keeps its existing request contract.

Use `.agents/` for coding-agent rules and skills in this milestone. The monorepo's `agents/` and `skills/` are available for capabilities built as part of TrackFlow projects. Read the README for the relevant directory before adding product code.

## Integration constraints

The [briefing](../BRIEFING.md) describes two warehouse systems, a legacy ERP, and limited centralized monitoring. Keep warehouse identity explicit when testing cross-site stock. Use synthetic records for coursework and keep source field mappings explicit. Live WMS and ERP integrations, the inventory API, and automatic alerts are planned.
