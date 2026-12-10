import assert from "node:assert/strict";
import test from "node:test";

process.env.NEXT_PUBLIC_API_URL = "https://tracker.example.test";
const { tracker, TrackerError } = await import("../src/lib/api.ts");

test("tracker rejects raw upstream errors and invalid success payloads", async (context) => {
  const signal = new AbortController().signal;
  const fetchMock = context.mock.method(globalThis, "fetch", async () => new Response(
    JSON.stringify({ detail: "private backend information" }), { status: 503 },
  ));
  await assert.rejects(tracker.list("", signal), (error) =>
    error instanceof TrackerError && error.status === 503
    && !error.message.includes("private backend information")
  );

  for (const body of ["<html>bad gateway</html>", '{"data":[null],"page":1,"limit":20,"total":1}']) {
    fetchMock.mock.mockImplementationOnce(async () => new Response(body));
    await assert.rejects(tracker.list("", signal), {
      message: "The tracker sent an unreadable response. Refresh the data before trying again.",
    });
  }

  const empty = { data: [], page: 1, limit: 20, total: 0 };
  fetchMock.mock.mockImplementationOnce(async () => Response.json(empty));
  assert.deepEqual(await tracker.list("", signal), empty);
});
