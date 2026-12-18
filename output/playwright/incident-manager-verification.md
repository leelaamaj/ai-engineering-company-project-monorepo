# Centralized Incident Manager verification

## Seed

`python scripts/seed_incidents.py` against a new isolated database inserted 95 records and reported five invalid rows (tracking number, carrier/country, category, email and missing closed score). A second run inserted zero, skipped 95 and reported the same five rows.

| Dimension | Verified values |
| --- | --- |
| Status | open 29, in_progress 0, resolved 52, discarded 14 |
| Category | lost_parcel 14, carrier_issue 45, delivery_failure 19, returns_issue 17; all others 0 |
| Origin | customer 95; branch and internal 0 |
| Branch | la_office 50, zaragoza_office 45; all others 0 |

## Automated checks

- `python -m unittest discover -s tests -v` — 10 passed, including analyzer, authenticated management endpoints, HTTP errors, lifecycle and seed metrics.
- `python -m unittest discover -s services/api/tests -v` — 12 passed.
- `node --check uis/backoffice/incident-manager/app.js` — passed.
- `npm run typecheck` — passed.
- `npm test` — 46 passed.
- `npm run build` — passed.

The Python checks used the locally available Python 3.12 interpreter and the existing API dependency environment.

## Browser evidence

Playwright opened the running FastAPI Backoffice with a synthetic review account and confirmed 95 rows, client validation, branch highlighting, bilingual labels, loading with disabled submit, successful creation and reset, filtered empty state, failed-list retry, failed-status rollback and independent summary failure/retry. HTTP 500 errors were deliberately simulated in the isolated preview. Screenshots were captured before the synthetic test incident was added.

- [Registration validation](incident-manager-validation.png)
- [Incident list](incident-manager-list.png)
- [Summary metrics](incident-manager-summary.png)
