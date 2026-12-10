import type {
  Candidate, CandidateInput, CandidatePage, CandidatePatch, NoteInput, NotesResponse,
} from "@/types/tracker";

const apiBase = process.env.NEXT_PUBLIC_API_URL?.replace(/\/+$/, "");

export class TrackerError extends Error {
  readonly status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.status = status;
  }
}

export function trackerMessage(error: unknown, fallback: string): string {
  return error instanceof TrackerError ? error.message : fallback;
}

function statusMessage(status: number): string {
  switch (status) {
    case 400:
    case 422:
      return "The tracker could not accept those values. Check the form and try again.";
    case 401:
    case 403:
      return "You do not have access to this tracker action. Contact support if you need access.";
    case 404:
      return "This tracker record could not be found. Return to the candidate list.";
    case 409:
      return "The tracker found a conflict. Check the existing records before trying again.";
    default:
      return "The tracker is temporarily unavailable. Try again shortly.";
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isCandidate(value: unknown): value is Candidate {
  return isRecord(value) && typeof value.id === "string" && value.id.length > 0
    && ["full_name", "email", "phone", "position", "status", "stage", "applied_at", "linkedin_url", "cv_url"]
      .every((key) => value[key] == null || typeof value[key] === "string")
    && (value.experience_years == null || Number.isFinite(value.experience_years));
}

function isCandidatePage(value: unknown): value is CandidatePage {
  return isRecord(value) && Array.isArray(value.data) && value.data.every(isCandidate)
    && typeof value.page === "number" && Number.isSafeInteger(value.page) && value.page >= 1
    && typeof value.limit === "number" && Number.isSafeInteger(value.limit) && value.limit >= 1
    && typeof value.total === "number" && Number.isSafeInteger(value.total) && value.total >= 0;
}

function isNotesResponse(value: unknown): value is NotesResponse {
  return isRecord(value) && Array.isArray(value.data) && value.data.every(
    (note) => isRecord(note) && typeof note.id === "string" && typeof note.content === "string"
      && (note.created_at == null || typeof note.created_at === "string")
  );
}

function request<T>(
  path: string, options: RequestInit, accepts: (value: unknown) => value is T,
): Promise<T>;
function request(path: string, options: RequestInit): Promise<void>;
async function request<T>(
  path: string, options: RequestInit, accepts?: (value: unknown) => value is T,
): Promise<T | void> {
  if (!apiBase) throw new TrackerError("The tracker is unavailable. Contact support to restore the connection.");

  let response: Response;
  try {
    response = await fetch(`${apiBase}${path}`, {
      cache: "no-store",
      ...options,
      headers: options.body ? { "Content-Type": "application/json" } : undefined,
    });
  } catch (error) {
    if (options.signal?.aborted) throw error;
    throw new TrackerError("Could not connect to the tracker. Check your connection and try again.");
  }

  if (!response.ok) throw new TrackerError(statusMessage(response.status), response.status);
  if (!accepts) return;

  const invalidResponse = "The tracker sent an unreadable response. Refresh the data before trying again.";
  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    throw new TrackerError(invalidResponse);
  }
  if (!accepts(payload)) throw new TrackerError(invalidResponse);
  return payload;
}

function recordPath(id: string) {
  return `/records/${encodeURIComponent(id)}`;
}

export const tracker = {
  async list(query: string, signal: AbortSignal) {
    const params = new URLSearchParams(query);
    params.set("limit", "20");
    return await request<CandidatePage>(`/records?${params}`, { signal }, isCandidatePage);
  },
  async get(id: string, signal: AbortSignal) {
    return await request<Candidate>(recordPath(id), { signal }, isCandidate);
  },
  async create(candidate: CandidateInput) {
    return await request<Candidate>("/records", { method: "POST", body: JSON.stringify(candidate) }, isCandidate);
  },
  async replace(id: string, candidate: CandidateInput) {
    return await request<Candidate>(recordPath(id), { method: "PUT", body: JSON.stringify(candidate) }, isCandidate);
  },
  async patch(id: string, change: CandidatePatch) {
    return await request<Candidate>(recordPath(id), { method: "PATCH", body: JSON.stringify(change) }, isCandidate);
  },
  async notes(id: string, signal: AbortSignal) {
    return await request<NotesResponse>(`${recordPath(id)}/notes`, { signal }, isNotesResponse);
  },
  async addNote(id: string, note: NoteInput) {
    await request(`${recordPath(id)}/notes`, { method: "POST", body: JSON.stringify(note) });
  },
  async deleteNote(id: string, noteId: string) {
    await request(`${recordPath(id)}/notes/${encodeURIComponent(noteId)}`, { method: "DELETE" });
  },
};
