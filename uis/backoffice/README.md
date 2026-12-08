# TrackFlow Backoffice

Start the [Backoffice API](../../services/api/README.md) and the [Next.js app](../talent-pipeline-tracker/README.md). Sign in at
[127.0.0.1:3000/login](http://127.0.0.1:3000/login) and open the
[Backoffice home](http://127.0.0.1:3000/backoffice/). Both tools use the
same browser origin as the login page through the Next.js proxy.

The [session client](./session-client.mjs) is a native browser module so these
pages can load it directly. The Next.js tracker imports the same module for
TrackFlow authentication.

- **Incident Analysis** lets you upload a synthetic incident CSV, review the
  report, and download the aggregate results.
- **Supplier Directory** lets you filter suppliers by country and category,
  add suppliers, update shipment rates, and change status.
