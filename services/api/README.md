# TrackFlow Backoffice API

The same FastAPI process serves authentication, user profiles, Incident Analysis, and the Supplier Directory.
Use Python 3.11 or later and [uv](https://docs.astral.sh/uv/getting-started/installation/).
Run these commands from the monorepo root.

~~~sh
uv sync --project services/api --locked
(umask 077; test -e services/api/.env || {
  printf 'JWT_SECRET_KEY=%s\nACCESS_TOKEN_EXPIRE_MINUTES=30\n' "$(openssl rand -hex 32)" > services/api/.env
})
uv run --project services/api --locked uvicorn services.api.main:app --host 127.0.0.1 --port 8000
~~~

Open [Backoffice](http://127.0.0.1:8000/backoffice/) or
[API docs](http://127.0.0.1:8000/docs). Use a single API worker. Incident report
sessions expire after one hour or on restart. Supplier records persist in
services/api/.data/suppliers.json by default. Set SUPPLIER_DB_PATH to use
another file. The API seeds the initial 15 briefing records on first startup
and preserves later edits and deletions. Accounts and profiles persist in the
separate `services/api/.data/accounts.json` TinyDB file. Set `AUTH_DB_PATH` to
use an isolated file while testing. To seed the supplier file explicitly, stop its
API worker and run the project's seed command.

~~~sh
uv run --project services/api --locked seed
~~~

Deploy this service only within an access-controlled internal environment.

## Authentication

Open `/docs`, expand `POST /users`, and register a synthetic account. Send a
JSON body containing `email` and `password`. The optional `name`, `phone`, and
`address` fields are written to the linked profile. Passwords must contain
8–72 UTF-8 bytes. The client receives the user ID, email, role, active status,
and creation time.

Call `POST /auth/login` with form fields `username` (the email address) and
`password`. Send its `access_token` as `Authorization: Bearer <token>` on every
protected API request. In Swagger UI, **Authorize** performs this exchange and
attaches the token automatically. Run `GET /auth/me` to check the user and
profile details. Try the same request while logged out to verify the `401`.

| Method and path | Access |
| --- | --- |
| `POST /users` | Public, creates a user and linked profile |
| `POST /auth/login` | Public, requires valid active credentials |
| `GET /users` | Admin |
| `GET`, `PUT`, `DELETE /users/{user_id}` | Owner or admin. Role changes require admin access |
| `GET /auth/me` | Current authenticated user |
| `GET`, `PUT /profiles/me` | Current profile owner |
| All supplier and incident API routes below | Valid active bearer token |

A missing, invalid, or expired token returns `401`. An authenticated caller
without access to the requested resource receives `403`. Role and active status
come from TinyDB on each protected request. An account UUID is stored in the JWT
subject and can be referenced as `user_uuid` by later modules.

New registrations start with the `user` role. After registering the initial
administrator, stop the single API worker and run the following command against
the same account file. Restart the worker afterward.

~~~sh
uv run --project services/api --locked python -m promote_user review@example.com
~~~

`JWT_SECRET_KEY` and `ACCESS_TOKEN_EXPIRE_MINUTES` are read from
`services/api/.env` or the process environment, which takes precedence.
The secret must contain at least 32 bytes. Keep the generated secret and TinyDB
files local. The static Backoffice pages remain available for navigation. Their
existing data requests require bearer tokens once the frontend authentication
milestone connects to the API.

## Incident Analysis

- `POST /api/incidents/analyze` accepts a multipart `file` field with a UTF-8
  TrackFlow CSV and returns the aggregate report. An unreadable CSV returns
  `400`. Invalid rows within a readable CSV appear in the aggregate reasons.
- `GET /api/incidents/results/export` downloads `results.csv` for the latest
  successful analysis in the current session. It returns `404` when the
  session has no result and `403` when it belongs to a different authenticated
  user. The report cookie selects the export. The bearer token authenticates the caller.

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
curl -H "Authorization: Bearer ${ACCESS_TOKEN:?Set ACCESS_TOKEN from login}" \
  'http://127.0.0.1:8000/suppliers?country=Spain&category=carrier_last_mile'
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

## TrackFlow inventory

In Supabase, select **Connect → Transaction pooler → URI** and add the
connection string as `DATABASE_URL` in the ignored `services/api/.env`.
Use the assigned development database and keep SSL enabled for the hosted
connection. The API creates the `trackflow_inventory` PostgreSQL schema
on startup. TinyDB continues to own accounts and the existing Supplier
Directory. Without a configured URL, authenticated inventory requests return
503 and the existing application remains available.

The six `/inventory` routes require a valid bearer token. Use `/docs` to
register and authorize a synthetic account, then apply the worksheet fixtures.

~~~sh
uv run --project services/api --locked python -m seed_inventory warehouse@example.com
~~~

Each SKU row belongs to one warehouse. The same SKU code can exist at both
warehouses. The list returns one row and one stock count per warehouse SKU.
The composite foreign key enforces matching warehouse and SKU on movements.
Expected seed stock is 35 for the LA sneaker, 15 for its Zaragoza counterpart,
7 for the LA earbuds, and 0 for the remaining three SKUs.

Create a SKU with `POST /inventory/products`. Read live stock through
`GET /inventory/products` or `GET /inventory/products/{id}`. Register a goods
receipt or dispatch/loss with `POST /inventory/orders/inbound` or
`POST /inventory/orders/outbound`. Dispatches require a tracking number.
Losses use a null tracking number. Review the combined history at
`GET /inventory/orders`. A stock exit exceeding the warehouse balance
returns 400 with the available and requested quantities.

Run the PostgreSQL integration suite against a fresh, disposable database.

~~~sh
TRACKFLOW_TEST_DATABASE_URL=postgresql://localhost/trackflow_test \
  uv run --project services/api --locked python -m unittest discover -s services/api/tests -p test_inventory.py -v
~~~
