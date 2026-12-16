const sessionKey = "trackflow.accessToken";
const loginPage = "/backoffice/login/";

export const inventoryHome = "/backoffice/inventory/products/";

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

export function inventoryDestination(path) {
  const destination = new URL(path || inventoryHome, location.origin);
  const allowed = /^\/backoffice\/inventory\/(products|orders(?:\/(inbound|outbound))?)\/?$/;
  return destination.origin === location.origin && allowed.test(destination.pathname)
    ? destination.pathname + destination.search
    : inventoryHome;
}

export function openLogin(token, keepDestination = true) {
  if (localStorage.getItem(sessionKey) !== token) return;
  localStorage.removeItem(sessionKey);
  const destination = inventoryDestination(location.pathname + location.search);
  location.replace(keepDestination ? loginPage + "?next=" + encodeURIComponent(destination) : loginPage);
}

export function currentToken() {
  return localStorage.getItem(sessionKey);
}

let configuredBase;
async function inventoryBase() {
  configuredBase ??= fetch("/backoffice/inventory-config", { cache: "no-store" }).then(async (response) => {
    if (!response.ok) throw new Error("Could not load the inventory API configuration.");
    return (await response.json()).base_url || location.origin;
  });
  return configuredBase;
}

async function request(path, { method = "GET", body, authenticated = true, base = location.origin } = {}) {
  const token = currentToken();
  if (authenticated && !token) {
    openLogin(token);
    throw new ApiError("Sign in to continue.", 401);
  }
  const headers = new Headers();
  if (authenticated) headers.set("Authorization", `Bearer ${token}`);
  if (body instanceof URLSearchParams) headers.set("Content-Type", "application/x-www-form-urlencoded");
  else if (body) headers.set("Content-Type", "application/json");
  let response;
  try {
    response = await fetch(new URL(path, base), {
      method, headers, body, cache: "no-store", redirect: "error",
    });
  } catch {
    throw new ApiError("Could not reach TrackFlow. Check your connection and try again.", 0);
  }
  if (authenticated && response.status === 401) openLogin(token);
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg).filter(Boolean).join(" ")
      : typeof detail === "string" ? detail : data?.message;
    throw new ApiError(message || `TrackFlow returned an error (HTTP ${response.status}).`, response.status);
  }
  if (data === null) throw new ApiError("TrackFlow returned an unreadable response.", response.status);
  if (authenticated && token !== currentToken()) throw new ApiError("Your session changed. Reload the page.", 401);
  return data;
}

export async function signIn(email, password) {
  const body = new URLSearchParams({ username: email, password });
  const data = await request("/auth/login", { method: "POST", body, authenticated: false });
  if (!data.access_token) throw new Error("TrackFlow did not return a session token.");
  localStorage.setItem(sessionKey, data.access_token);
}

async function inventoryRequest(path, options) {
  return request("/inventory" + path, { ...options, base: await inventoryBase() });
}

export const identity = () => request("/auth/me");
export const listSkus = () => inventoryRequest("/products");
export const loadSku = (id) => inventoryRequest(`/products/${encodeURIComponent(id)}`);
export const listOrders = () => inventoryRequest("/orders");
export const createMovement = (direction, fields) => inventoryRequest("/orders/" + direction, {
  method: "POST", body: JSON.stringify(fields),
});
