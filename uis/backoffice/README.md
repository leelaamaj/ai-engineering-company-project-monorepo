# TrackFlow Backoffice

Start the [Backoffice API](../../services/api/README.md), then open the
[Backoffice home](http://127.0.0.1:8000/backoffice/). Both tools use the same
origin as the API.

- **Incident Analysis** lets you upload a synthetic incident CSV, review the
  report, and download the aggregate results.
- **Supplier Directory** lets you filter suppliers by country and category,
  add suppliers, update shipment rates, and change status.

## Incident Manager

Open `/backoffice/incident-manager/` from the Backoffice menu. Register a synthetic account in Swagger (`POST /users`), then sign in. The page supports English and Spanish, required-field validation, branch highlighting, lifecycle updates, four independent filters and summary totals. It uses the existing JWT API and persists only the session token in browser storage. See the [API seed and setup instructions](../../services/api/README.md).
