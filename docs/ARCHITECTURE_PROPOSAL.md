# TrackFlow Backend Architecture Proposal

**For Andrés Kim, CTO, and the TrackFlow Tech team**

**Status** — Proposed for sprint planning

## Decision

Build a **modular monolith** with one FastAPI application. Give inventory, orders, shipments, and returns their own modules inside the API. Within each module, keep HTTP handling, business rules, and calls to external systems separate. Start with a read-only inventory lookup for Warehouse Operations in Los Angeles and Zaragoza.

TrackFlow's warehouses use different inventory systems, one commercial system and one spreadsheet. Staff lack a shared view of stock, and the same fulfillment flow eventually connects orders, carriers, and returns. A seven-person technology team already supports a legacy ERP and undocumented integrations. One backend deployment gives the team one place to debug an inventory request, while adapters keep warehouse and carrier formats out of the application rules. [TrackFlow company briefing](https://github.com/leelaamaj/ai-engineering-company-project-monorepo/blob/main/CONTEXT.md)

| Option | Tradeoff for TrackFlow |
| --- | --- |
| **Modular monolith** | One API release and one set of operational checks. Domains can share a deployment while retaining clear owners. A process failure can affect multiple domains, so external calls need bounded timeouts and clear failure handling. |
| **Independently deployed services** | Useful if public tracking needs independent scaling or uptime. Starting here would add network contracts, deployment coordination, and cross-service debugging before the first inventory workflow exists. |
| **Serverless functions** | A candidate for future tasks with discrete triggers, such as handling a carrier notification. Splitting the core API into functions now would spread shared settings, error handling, and integration diagnosis across more execution units. |

Revisit a separate tracking deployment if tracking traffic repeatedly slows internal workflows or if it needs a distinct release or uptime policy. Use measured traffic, latency, and incident impact to make that decision.

## Module boundaries and data flow

Keep the website, backoffice, and API in the company monorepo. Use `services/api` as the API project root. This tree shows the proposed target layout, with the inventory module as the first sprint's implementation.

```text
services/api/
├── pyproject.toml
├── app/
│   ├── main.py                  # Create the app and include domain routers
│   ├── core/
│   │   └── config.py            # API and integration settings
│   ├── domains/
│   │   ├── inventory/
│   │   │   ├── router.py        # HTTP paths and error mapping
│   │   │   ├── schemas.py       # Request and response models
│   │   │   └── service.py       # Availability and freshness rules
│   │   ├── orders/              # router.py, schemas.py, service.py
│   │   ├── shipments/           # router.py, schemas.py, service.py
│   │   └── returns/             # router.py, schemas.py, service.py
│   └── integrations/
│       ├── warehouses/          # Commercial system and spreadsheet adapters
│       ├── erp/                 # Legacy ERP adapter
│       └── carriers/            # Carrier adapters
└── tests/                       # API contracts and domain behavior
uis/
├── website/                     # Corporate site and future recipient tracking
└── backoffice/                  # Internal operations UI
```

`main.py` composes the app with `include_router`. Each domain has an `APIRouter` with its own prefix and OpenAPI tag. Routers handle validation, access checks, and HTTP responses. Services own decisions such as stock freshness and return eligibility. Adapters translate external fields and errors into application types. If a returns workflow needs shipment information, it calls the shipment service's interface. This keeps carrier details out of the returns module. Typed settings loaded from the server environment configure endpoints and timeouts centrally. [FastAPI Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/) · [FastAPI Settings and Environment Variables](https://fastapi.tiangolo.com/advanced/settings/)

```mermaid
flowchart LR
    BO["Backoffice"] -->|"HTTPS JSON"| API["FastAPI application"]
    WEB["Website and future tracking page"] -.->|"Future public tracking JSON"| API
    API --> INV["Inventory router and service"]
    API --> ORD["Orders router and service"]
    API --> SHIP["Shipments and tracking router and service"]
    API --> RET["Returns router and service"]
    INV --> LA["Los Angeles warehouse adapter"]
    INV --> ZG["Zaragoza warehouse adapter"]
    ORD --> ERP["Legacy ERP adapter"]
    SHIP --> CAR["Carrier adapters"]
    RET -->|"Shipment lookup"| SHIP
```

For a stock lookup, the router validates the SKU and optional warehouse filter. The inventory service queries the requested warehouse adapters, with a deadline for each source, and returns one normalized row per warehouse with `warehouse`, `available_quantity`, `as_of` in UTC, and `state`. Each adapter maps the TrackFlow SKU to its source identifier. The warehouse systems remain authoritative for sprint one, so the API adds no inventory database or stock write path.

- **Fresh result** — Return the quantity and source timestamp. A quantity of zero means the warehouse confirmed that no units are available.
- **Stale result** — If the source provides a usable quantity older than the agreed freshness threshold, return it with its timestamp and a `stale` state. Use five minutes as the proposed starting threshold and confirm it with Warehouse Operations before rollout.
- **Absent at one warehouse** — If another warehouse recognizes the SKU, show the first site as `not_stocked` with a null quantity. This preserves the distinction between a site that carries the SKU and has run out and a site with no record for it.
- **Partial failure** — If a source times out and another returns usable data, return HTTP 200 with a top-level `partial` indicator and an `unavailable` row with a null quantity and timestamp. The UI can show the working location and flag the missing one.
- **No usable source** — Return HTTP 503 when all requested sources fail or when the only confirmed result is absence and another requested source is unavailable. Return HTTP 404 for an unknown SKU only when every requested source confirms it is absent.

## Proposed API contracts

Use `/api/v1` as the common prefix and use domain tags in Swagger UI. The stock lookup is the first sprint's business route. Later routes describe the domain boundaries for planning.

| Method and path | Router | Purpose | Phase |
| --- | --- | --- | --- |
| `GET /api/v1/inventory/{sku}` | Inventory | Read stock for both sites or narrow it with `?warehouse=los-angeles` or `?warehouse=zaragoza`. | First sprint |
| `POST /api/v1/orders` | Orders | Accept an order once the team agrees on validation and retry behavior. | Later |
| `GET /api/v1/orders/{order_id}` | Orders | Read order and fulfillment state for an authorized client or operator. | Later |
| `GET /api/v1/shipments/{shipment_id}` | Shipments | Read internal shipment status and normalized carrier events. | Later |
| `GET /api/v1/tracking/{tracking_token}` | Shipments | Return a limited recipient-facing tracking view using an opaque tracking reference. | Later |
| `POST /api/v1/returns` | Returns | Request a return for an order item. | Later |
| `GET /api/v1/returns/{return_id}` | Returns | Read return and collection status. | Later |

Define an explicit response model for each route. The internal shipment contract can include operational status and diagnostic details. The future public tracking contract should expose only recipient-safe fields such as delivery status and milestone timestamps. Return a useful validation error for malformed input, and keep provider error bodies and credentials inside the backend. [FastAPI Response Model](https://fastapi.tiangolo.com/tutorial/response-model/)

## Frontend and deployment

Retain a single repository so contract and UI changes can be reviewed together. Deploy the web UIs separately from the FastAPI service. The backoffice calls the API over HTTPS and uses the versioned JSON schema as its integration contract. Configure the browser-visible `API_BASE_URL` for each environment. Keep warehouse credentials, ERP credentials, and provider URLs in server settings. Use a Python virtual environment and declare only the backend's dependencies in its own project.

For cross-origin browser requests, allow the explicit backoffice origin for each deployment and the exact development origin, including its port. Limit methods and headers to those required by the browser client. Add the public website origin only when it needs API access. Require operator access checks on internal routes before rollout because browser CORS rules do not authorize requests. [FastAPI Settings and Environment Variables](https://fastapi.tiangolo.com/advanced/settings/) · [FastAPI CORS](https://fastapi.tiangolo.com/tutorial/cors/)

## Risks and first-sprint acceptance

| Risk | Mitigation | What to watch |
| --- | --- | --- |
| Routes or UI screens develop their own stock and returns rules. | Keep decisions in domain services and test the service independently of HTTP and external APIs. | The same input gives different results across endpoints or UIs. |
| A stale source is mistaken for zero stock or a current total. | Return per-site timestamps, explicit freshness states, and null quantities for unavailable sources. Have the UI render these states directly. | Stale and unavailable lookups per warehouse. |
| A slow warehouse, ERP, or carrier stalls an entire request. | Bound adapter calls by provider timeouts. Log request ID, provider, duration, and outcome without recording credentials or customer data. | Provider timeout rate and request latency by domain. |
| A public route exposes internal shipment data. | Use separate public and internal response models and verify operator access checks on internal endpoints. | Response contract tests detect an unexpected field or unauthorized access. |

Accept the first sprint when Warehouse Operations can look up a known SKU across both sites or at one site, see the timestamp for each quantity, and distinguish confirmed zero stock from stale or unavailable data. Exercise both adapters with representative fixtures and check the single-site, partial result, total outage, and unknown-SKU cases. Verify cross-origin access from the approved backoffice origin and access enforcement on the inventory route. Review timeout counts and lookup latency after the initial internal rollout before expanding to order ingestion.
