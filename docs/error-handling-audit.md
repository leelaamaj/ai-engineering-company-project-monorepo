# TrackFlow error handling audit

The audit reviewed TrackFlow main at `9ad1549` before changes. The review covered the Tracker, both Backoffice screens, FastAPI routes and dependencies, Python scripts, the public website, the Operations Lab, and the agent template.

| Severity | Location before changes | Finding | Planned correction |
| --- | --- | --- | --- |
| High | `uis/talent-pipeline-tracker/src/lib/api.ts:12–36` | Raw errors, missing parsing catch, and an unchecked success body can expose upstream details or break rendering. | Map statuses to safe copy and check the response shape before rendering. |
| High | `uis/backoffice/incidents/app.js:49–103` | Raw errors escape from HTTP and JSON handling. Export has no progress or completion message; overlap can leave controls in an invalid state. | Separate request, decoding, and rendering. Show operation-specific progress, completion, and recovery. |
| High | `uis/backoffice/suppliers/directory.js:37–55, 105–175, 236–266` | Missing scoped network handling. Raw errors reach alerts. A failed list load has no retry control, and mutations lack visible progress. | Guard the fetch, validate the payload, add list retry, and give mutations pending and recovery states. |
| High | `services/api/main.py:45–52` | Validation messages or locations can contain submitted input. Unexpected failures lack an application JSON response and can emit raw exception output. | Keep the detail envelope, use safe validation copy, and give unexpected failures a sanitized JSON response. |
| Medium | `services/api/routes/incidents.py:32–40`, `services/api/routes/accounts.py:64–71`, `services/api/security.py:75–83` | Bounds checks, expected exceptions, and failing operations overlap in catch scopes. Upload read failures are unclassified. | Narrow the existing catches and classify upload I/O separately. |
| Medium | `uis/talent-pipeline-tracker/src/hooks/use-resource.ts:15–28`, `src/components/candidate-*.tsx` under that app | The hook and mutation components accept raw error messages. Some errors have no recovery instruction; failed note deletion closes the dialog. | Display trusted request errors only, keep failed deletion actionable, and settle pending operations reliably. |
| Medium | `services/api/seed.py:4–11`, `services/api/promote_user.py:10–22`, `skills/data-analysis/scripts/pandas_clean.py:8–30` | Storage, configuration, and malformed CSV failures can print tracebacks. The cleaning example prints source rows and column names. | Report safe failures to stderr with nonzero exits and keep cleaning output aggregate. |
| Low | `scripts/analyze.py:49–71` | Input parsing is already guarded and the header is validated. Export catches OS errors but misses CSV writer errors. | Preserve validation and cover both write failure types. |

Public website language preferences and Operations Lab inventory persistence already have local fallbacks. The website inquiry form is a local simulation. The agent template has no provider call and the FastAPI service has no outbound HTTP or LLM integration in this revision. Both Backoffice API areas require bearer authentication on this baseline. This branch preserves that requirement and points to the existing authenticated API interface.

## Verification

- FastAPI and incident workflows passed 20 Python tests, including authentication headers, sanitized validation and server errors, rollback after a failed account write, supplier operations, and CSV upload/export.
- The Tracker passed lint, type checking, five tests, and its production build. With the local synthetic fixture, searching for `retry once` displayed a readable error, and retry settled to the normal result state.
- The Backoffice Supplier Directory displayed an authorization error, API documentation link, and retry control against the local API. Authenticated supplier and incident success paths were verified via the API tests. The separate sign-in UI branch is outside this milestone.
- The root type check, 46 shared TypeScript tests, and Operations Lab build passed. The changed JavaScript passed Node syntax checks.
- Synthetic CLI checks covered missing incident input, corrupt supplier and account databases, valid CSV cleanup, and malformed CSV failure. Fatal cases wrote safe messages to stderr and exited with code 1.
