# TrackFlow test plan

This plan was written before the milestone tests. The scope is the auth API on
TrackFlow main at `9ad1549`, along with the Supplier Directory and Incident
Analysis Backoffice groups and the Talent Pipeline Tracker helpers.

## Authentication API

| Endpoint or component | Happy path | Edge case | Failure mode |
| --- | --- | --- | --- |
| Register, `POST /users` | New account links to its profile and stores a password hash | Email case normalization rejects duplicates without another profile | Empty or oversized password creates no record; existing rollback test covers storage failure |
| Login, `POST /auth/login` | Correct credentials issue a time-limited token for the user | Normalized email and minimum password length | Empty or incorrect credentials, unknown email, inactive account |
| Identity, `GET /auth/me` | Valid bearer token returns the associated account and profile | Optional profile fields are absent until filled | Expired, malformed, or missing token; account without a profile |
| User list, `GET /users` | Administrator sees fixture users | Administrator in a single-record database | Regular user is denied |
| User read, `GET /users/{id}` | Owner can read their account | Administrator requests a missing UUID | A different regular user is denied |
| User update, `PUT /users/{id}` | An owner changes email and password | Empty update keeps the account unchanged; duplicate email keeps the existing address | A different user cannot mutate the account |
| User deletion, `DELETE /users/{id}` | Owner deletes the account and its profile | Administrator repeats deletion of an already removed account | A different user cannot delete the account |
| Profile read, `GET /profiles/me` | Owner retrieves their profile | Account with an unfilled profile has optional fields unset | Missing bearer token or missing profile |
| Profile update, `PUT /profiles/me` | Update one field and read it back | Clearing one value with explicit null preserves omitted fields | An unauthenticated update leaves the old profile intact |
| JWT helpers | Resolve an issued token to its account and verify configured lifetime | A valid token stops resolving after safe synthetic account deactivation | Expired token and plain malformed input are rejected |

Endpoint checks assert domain decisions and persisted state, using existing
FastAPI handlers. Per-test temporary databases keep fixtures independent and
avoid production accounts. JWT cases use disposable signing settings and
fixed offsets around the test time so no test must sleep.

## Backoffice extras

- **Suppliers**. Create a synthetic supplier, apply combined filters, and update
  its rate and status. Verify that an empty filter result is valid and a
  missing record or invalid rate leaves the data intact.
- **Incidents**. Analyze a minimal synthetic CSV and export its report. Verify
  that one bad row is counted while valid rows still contribute. An expired
  report or malformed file needs to produce the expected business decision.
- **Frontend**. Check candidate input normalization, URL validation, and
  filter-query sanitization using Jest. The active baseline has no TypeScript
  authentication utilities. Python owns token and password handling here.

## AI-assisted case review

Include the distinction between omitting a profile field and clearing it,
email duplicates that differ only by case, and the status of a token after
ordinary account deactivation. These cases were identified during the
AI-assisted test design pass because a standard happy path would miss them.

### Bug found and fixed

The Jest cases for `0x10` and `1e2` initially failed. JavaScript's
`Number()` treated those values as pages 16 and 100. The Tracker now requires
decimal digits before converting the page and still checks the resulting
integer range. The two regression cases now pass.

## Run the suites

Use Python 3.12 and uv for the API. From the monorepo root:

```sh
cd services/api
uv sync --locked
uv run pytest
uv run pytest --cov
```

The pytest run includes the new auth suites in `tests/auth/`, the two
Backoffice test modules, the existing API tests, and the shared incident
tests under the monorepo's root `tests/`. For only the two new Backoffice
suites, from `services/api` run:

```sh
uv run pytest tests/test_backoffice_supplier_logic.py tests/test_backoffice_incident_logic.py
```

For the frontend, from the monorepo root use Node.js 22.18 or later:

```sh
cd uis/talent-pipeline-tracker
npm ci
npx --no-install jest --coverage
npm test
```

Jest covers form validation, allowed link schemes, and query parameters.
The original Node tests continue to exercise the Tracker's utilities.

## Verified results

| Command or area | Result |
| --- | --- |
| `uv run pytest` and `uv run pytest --cov` | 64 passed in each run |
| Authentication statement coverage | 96.2% combined, with 99% in account storage and validation, 100% in auth routes, and 82% in JWT and configuration code |
| Backoffice route statement coverage | 100% Suppliers and 96% Incidents |
| `npx --no-install jest --coverage` | 12 passed, 92.15% statements and 90.69% lines across the configured frontend files |
| Tracker lint, type check, existing Node tests, production build | All passed, including 4 existing Node tests |

Coverage is measured on the listed modules. The tests use synthetic data and
exercise domain behavior locally. This milestone starts from the merged
authentication API. The separately submitted error-handling and sign-in branches
are outside this baseline.
