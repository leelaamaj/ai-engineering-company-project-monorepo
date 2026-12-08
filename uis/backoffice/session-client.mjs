// @ts-check

export const sessionKey = "trackflow.accessToken";

/** @param {string | null} [token] */
export function clearSession(token = localStorage.getItem(sessionKey)) {
  // A response from an older session must never clear a newer login.
  if (localStorage.getItem(sessionKey) !== token) return;
  localStorage.removeItem(sessionKey);
  window.location.replace("/login");
}

/**
 * @param {string} path
 * @param {RequestInit} [options]
 * @returns {Promise<Response | null>} Null when a protected request has no session.
 */
export async function sessionFetch(path, options = {}, requiresSession = true) {
  const url = new URL(path, window.location.origin);
  if (url.origin !== window.location.origin) throw new Error("Invalid TrackFlow API origin.");

  const token = requiresSession ? localStorage.getItem(sessionKey) : null;
  if (requiresSession && !token) {
    clearSession(token);
    return null;
  }

  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(url, { ...options, headers, cache: "no-store", redirect: "error" });
  if (requiresSession && response.status === 401) clearSession(token);
  return response;
}
