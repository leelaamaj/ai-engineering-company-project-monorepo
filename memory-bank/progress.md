# TrackFlow progress

## Current state

- TrackFlow and the warehouse inventory focus are recorded in [company-choice.md](../company-choice.md). The bilingual [public website](../uis/website/README.md) and [shared TypeScript types](../packages/shared/types/index.ts) are on the fork's main branch.
- The approved AI-driven engineering milestone merged in PR #5. It added the [official briefing](../BRIEFING.md), business and technical memory, the [delivery workflow](../AGENTS.md), an [always-active development rule](../.agents/rules/trackflow-boundaries.md), and a [review skill](../.agents/skills/review-inventory-fixtures/SKILL.md) for synthetic inventory fixtures.
- Verified the briefing against the official Git blob, resolved all 32 relative links, and passed the skill frontmatter validator. Exercised the fixture review procedure with a passing two-site sample and failing samples covering invalid rows, missing warehouse coverage, and a missing mapping. The pull request records the rubric evidence.

- The [Operations Lab](../uis/operations-demo/README.md) refreshes inventory and reports after the browser restores the filter defaults. Chrome checks at desktop and mobile widths restored all three rows from both filtered and empty states. The 46 unit tests, TypeScript check, and production build passed.

## Company-choice milestone

The company-choice submission was approved and merged in PR #3. The company profiles, TrackFlow selection, automation challenge, and agent idea are recorded in [company-choice.md](../company-choice.md). The [checkout evidence](../docs/company-checkout-evidence.md) and [milestone verification](../docs/company-milestone-verification.md) preserve the original checks.

## Backoffice integration

The original TrackFlow repository is the active coursework repository. Incident Analysis and Supplier Directory share one API and a Backoffice home. The earlier submission links still show the original reviewed revisions. See the [Backoffice setup and checks](../services/api/README.md).

## Authentication API milestone

- The [Backoffice API](../services/api/README.md) issues expiring JWTs and
  protects all eight existing supplier and incident routes. Independent TinyDB
  user and profile records share a stable user UUID. The API checks the
  authenticated owner before returning that user's incident export.
- The 20 backend tests passed. Swagger verification confirmed registration,
  login, bearer authorization, a protected supplier list, and the expected
  `401` and `403` responses. See the [authentication walkthrough](walkthroughs/trackflow-auth-api-WALKTHROUGH.md).

## Next steps

1. In an inventory implementation milestone, agree on source mappings for both warehouses and add synthetic cases for source discrepancies and stock thresholds. Use the fixture review skill before relying on that data in tests.
2. Implement the shared inventory view, manual-review path for ambiguous email orders, and low-stock alerts in their respective product milestones.

Update this file as work lands. Record what was verified and any open decisions that affect the next change.

## Frontend authentication

- The Next.js app provides sign-in, registration, and profile editing. The Talent Pipeline and existing Backoffice share one validated browser session. The public website runs independently.
- Local browser checks verified registration, sign-in, profile persistence, supplier loading, incident CSV upload and export, logout, and session clearing on HTTP 401. The public website passed all 20 browser tests. Course submission awaits the API prerequisite.

## Password recovery and change

- The API and frontend implement recovery email requests, single-use links, and signed-in password changes. The 18 API tests and eight incident tests passed. They cover expiry, concurrent redemption, rollback, wrong current passwords, and the password sign-in transition. The Next.js lint, type check, tests, and production build passed.
- The mobile browser test exercised recovery and change with a simulated Resend transport. The live test then verified Resend delivery to an inbox, opened the delivered link through the local frontend, rejected the old password, accepted the new password, and confirmed that a second redemption returned HTTP 400. The 4Geeks checklist saved all 24 password recovery items.
