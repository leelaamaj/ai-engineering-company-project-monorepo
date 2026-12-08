import { clearSession, sessionFetch, sessionKey } from "./session-client.mjs";

const content = document.querySelector("[data-protected]");
const status = document.querySelector("[data-session-status]");

export async function trackflowFetch(path, options = {}) {
  const response = await sessionFetch(path, options);
  if (!response) throw new Error("Sign in to continue.");
  return response;
}

const openingToken = localStorage.getItem(sessionKey);
export const sessionReady = trackflowFetch("/auth/me").then((response) => {
  if (response.status === 401 || localStorage.getItem(sessionKey) !== openingToken) return false;
  if (!response.ok) throw new Error("Session unavailable");
  content.hidden = false;
  status.hidden = true;
  return true;
}).catch(() => {
  if (openingToken && localStorage.getItem(sessionKey) === openingToken) {
    status.textContent = "TrackFlow could not verify your session. Reload the page to try again.";
  }
  return false;
});

document.querySelector("[data-logout]").addEventListener("click", () => clearSession());
window.addEventListener("storage", (event) => {
  if ((event.key === sessionKey || event.key === null) && localStorage.getItem(sessionKey) !== openingToken) {
    content.hidden = true;
    window.location.reload();
  }
});
