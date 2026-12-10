"use client";

import { useEffect, useState } from "react";
import { TrackerError } from "@/lib/api";

type Resource<T> =
  | { status: "loading" }
  | { status: "success"; data: T }
  | { status: "error"; error: Error };

export function useResource<T>(key: string, load: (key: string, signal: AbortSignal) => Promise<T>) {
  const [version, setVersion] = useState(0);
  const [result, setResult] = useState<{ key: string; version: number; state: Resource<T> }>();

  useEffect(() => {
    const controller = new AbortController();
    async function fetchResource() {
      let state: Resource<T> = { status: "loading" };
      try {
        const data = await load(key, controller.signal);
        state = { status: "success", data };
      } catch (error) {
        const failure = error instanceof TrackerError ? error : new Error("The request failed. Try again.");
        state = { status: "error", error: failure };
      } finally {
        if (!controller.signal.aborted) {
          setResult({ key, version, state });
        }
      }
    }
    void fetchResource();
    return () => controller.abort();
  }, [key, load, version]);

  const state: Resource<T> = result?.key === key && result.version === version
    ? result.state
    : { status: "loading" };

  return {
    state,
    refresh: () => setVersion((current) => current + 1),
    update: (data: T) => setResult({ key, version, state: { status: "success", data } }),
  };
}
