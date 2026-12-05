# TrackFlow Backoffice API

The same FastAPI process serves Incident Analysis and the Supplier Directory.
Use Python 3.11 or later and [uv](https://docs.astral.sh/uv/getting-started/installation/).
Run these commands from the monorepo root.

~~~sh
uv sync --project services/api --locked
uv run --project services/api --locked uvicorn services.api.main:app --host 127.0.0.1 --port 8000
~~~

Open [Backoffice](http://127.0.0.1:8000/backoffice/) or
[API docs](http://127.0.0.1:8000/docs). Use a single API worker. Incident report
sessions expire after one hour or on restart. Supplier records persist in
services/api/.data/suppliers.json by default. Set SUPPLIER_DB_PATH to use
another file. The API seeds the initial 15 briefing records on first startup
and preserves later edits and deletions. To seed a file explicitly, stop its
API worker and run the project's seed command.

~~~sh
uv run --project services/api --locked seed
~~~

Deploy this service only within an access-controlled internal environment.

## Incident Analysis

- `POST /api/incidents/analyze` accepts a multipart `file` field with a UTF-8
  TrackFlow CSV and returns the aggregate report. An unreadable CSV returns
  `400`. Invalid rows within a readable CSV appear in the aggregate reasons.
- `GET /api/incidents/results/export` downloads `results.csv` for the latest
  successful analysis in the current session. It returns `404` when the
  session has no result.

## Supplier Directory

| Method and path | Behavior |
| --- | --- |
| `POST /suppliers` | Register a supplier and return its ID with the complete record |
| `GET /suppliers` | List suppliers, optionally using `country`, `category`, or both |
| `GET /suppliers/{id}` | Read one supplier by TinyDB ID |
| `PATCH /suppliers/{id}/rate` | Set `rate_per_shipment` and update its UTC timestamp |
| `PATCH /suppliers/{id}/status` | Set `status` to `active` or `suspended` |
| `DELETE /suppliers/{id}` | Remove a supplier and return its ID |

Example query:

```sh
curl 'http://127.0.0.1:8000/suppliers?country=Spain&category=carrier_last_mile'
```

## Tests and incident CLI

Run from the monorepo root.

~~~sh
uv run --project services/api --locked python scripts/analyze.py scripts/incidents-trackflow.csv
uv run --project services/api --locked python -m unittest discover -s tests -v
uv run --project services/api --locked python -m unittest discover -s services/api/tests -v
~~~

The incident fixture is synthetic and matches the briefing metrics. Set
TRACKFLOW_OFFICIAL_FIXTURE to a local official fixture path for a comparison.
