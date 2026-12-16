# TrackFlow Backoffice

Start the [Backoffice API](../../services/api/README.md), then open the
[Backoffice home](http://127.0.0.1:8000/backoffice/). Both tools use the same
origin as the API.

- **Incident Analysis** lets you upload a synthetic incident CSV, review the
  report, and download the aggregate results.
- **Supplier Directory** lets you filter suppliers by country and category,
  add suppliers, update shipment rates, and change status.

## Warehouse inventory

This milestone adds four pages to the existing FastAPI-hosted static Backoffice.
The Inventory link opens the warehouse SKU list. Each row links to a stock entry
or exit form with its warehouse SKU selected. Movement history shows every
recorded entry and exit with the creator's TinyDB UUID.

Open [Warehouse SKUs](http://127.0.0.1:8000/backoffice/inventory/products/)
and sign in with an existing synthetic TrackFlow account. Refer to the API
README for account registration, setup and synthetic fixtures. All four pages
verify the active user before loading inventory and redirect expired sessions
to sign-in. Stock badges show empty (0), low (1–9), and healthy (10+).

The API defaults to the application's own origin. To use the configuration
option in the assignment, set `NEXT_PUBLIC_INVENTORY_API_URL=http://localhost:8000`
in ignored `uis/backoffice/.env.local` and open the Backoffice at
`http://localhost:8000/backoffice/`. This setting is a public API origin.
Keep tokens and database credentials out of it. A separate origin must
explicitly allow requests from the Backoffice origin.
