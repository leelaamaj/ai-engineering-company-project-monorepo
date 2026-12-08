export const sessionKey = "trackflow.accessToken";

export type ProfileFields = {
  name: string | null;
  phone: string | null;
  address: string | null;
};

export type Identity = { email: string; profile: ProfileFields };

type ValidationProblem = { loc: string[]; msg: string };
export type FieldErrors = Record<string, string>;

export class TrackFlowError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly fields: FieldErrors = {},
  ) {
    super(message);
  }
}

function clearSession(token: string | null = localStorage.getItem(sessionKey)) {
  if (localStorage.getItem(sessionKey) !== token) return;
  localStorage.removeItem(sessionKey);
  window.location.replace("/login");
}

export function logout() {
  clearSession();
}

async function trackflowRequest<T>(path: string, options: RequestInit = {}, protectedRequest = false): Promise<T> {
  const headers = new Headers(options.headers);
  const token = protectedRequest ? localStorage.getItem(sessionKey) : null;
  if (protectedRequest) {
    if (!token) {
      clearSession(token);
      throw new TrackFlowError("Sign in to continue.", 401);
    }
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(path, { ...options, headers, cache: "no-store", redirect: "error" });
  if (response.ok) return response.json() as Promise<T>;

  if (protectedRequest && response.status === 401) clearSession(token);
  const body = await response.json().catch(() => ({}));
  const detail: string | ValidationProblem[] | undefined = body.detail;
  const fields = Array.isArray(detail)
    ? Object.fromEntries(detail.map(({ loc, msg }) => [loc.at(-1), msg.replace(/^Value error, /, "")]))
    : {};
  throw new TrackFlowError(
    typeof detail === "string" ? detail : "Check the form and try again.",
    response.status,
    fields,
  );
}

export async function signIn(email: string, password: string) {
  const session = await trackflowRequest<{ access_token: string }>("/auth/login", {
    method: "POST",
    body: new URLSearchParams({ username: email, password }),
  });
  localStorage.setItem(sessionKey, session.access_token);
}

function json(method: string, body: object) {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
}

export function register(email: string, password: string, profile: ProfileFields) {
  return trackflowRequest("/users", json("POST", { email, password, ...profile }));
}

export function getIdentity(signal?: AbortSignal) {
  return trackflowRequest<Identity>("/auth/me", { signal }, true);
}

export function saveProfile(profile: ProfileFields) {
  return trackflowRequest<ProfileFields>("/profiles/me", json("PUT", profile), true);
}

export function requestPasswordReset(email: string) {
  return trackflowRequest<{ message: string }>("/auth/forgot-password", json("POST", { email }));
}

export function resetPassword(token: string, newPassword: string) {
  return trackflowRequest<{ message: string }>("/auth/reset-password", json("POST", {
    token,
    new_password: newPassword,
  }));
}

export function changePassword(currentPassword: string, newPassword: string) {
  return trackflowRequest<{ message: string }>("/auth/change-password", json("POST", {
    current_password: currentPassword,
    new_password: newPassword,
  }), true);
}
