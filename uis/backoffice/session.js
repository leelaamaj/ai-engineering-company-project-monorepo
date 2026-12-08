const sessionKey = "trackflow.accessToken";
const content = document.querySelector("[data-protected]");
const status = document.querySelector("[data-session-status]");

function goToLogin(token) {
  if (localStorage.getItem(sessionKey) !== token) return;
  localStorage.removeItem(sessionKey);
  window.location.replace("/login");
}

export async function trackflowFetch(path, options = {}) {
  const url = new URL(path, window.location.origin);
  if (url.origin !== window.location.origin) throw new Error("Invalid TrackFlow API origin.");

  const token = localStorage.getItem(sessionKey);
  if (!token) {
    goToLogin(token);
    throw new Error("Sign in to continue.");
  }
  const headers = new Headers(options.headers);
  headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(url, { ...options, headers, cache: "no-store", redirect: "error" });
  if (response.status === 401) goToLogin(token);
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

document.querySelector("[data-logout]").addEventListener("click", () => goToLogin(localStorage.getItem(sessionKey)));
window.addEventListener("storage", (event) => {
  if ((event.key === sessionKey || event.key === null) && localStorage.getItem(sessionKey) !== openingToken) {
    content.hidden = true;
    window.location.reload();
  }
});
