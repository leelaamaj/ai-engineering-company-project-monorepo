class RequestError extends Error {}

export function requestMessage(error, fallback) {
  return error instanceof RequestError ? error.message : fallback;
}

export async function fetchResponse(path, options, messages = {}) {
  let response;
  try {
    response = await fetch(path, options);
  } catch (error) {
    if (options?.signal?.aborted) throw error;
    throw new RequestError("Could not reach the service. Check your connection and try again.");
  }

  if (!response.ok) {
    const shared = {
      401: "This action requires an authenticated session. Use the API documentation to authorize your account.",
      403: "You do not have access to this item. Contact support if you need access.",
      404: "This item is no longer available. Refresh the page and try again.",
      422: "The service could not accept those values. Check your entries and try again.",
    };
    throw new RequestError(messages[response.status] ?? shared[response.status]
      ?? "The service could not complete the request. Try again shortly.");
  }
  return response;
}

export async function readJson(response, accepts) {
  const message = "The service sent an unreadable response. Refresh the data before trying again.";
  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new RequestError(message);
  }
  if (!accepts(payload)) throw new RequestError(message);
  return payload;
}
