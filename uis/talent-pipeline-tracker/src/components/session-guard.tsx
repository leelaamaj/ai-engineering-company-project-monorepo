"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { getIdentity, logout, sessionKey, TrackFlowError } from "@/lib/trackflow-auth";

export function SessionGuard({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [result, setResult] = useState<{ pathname: string; state: "ready" | "unavailable" }>();
  const state = result?.pathname === pathname ? result.state : "checking";
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const token = localStorage.getItem(sessionKey);
    getIdentity(controller.signal).then(() => {
      if (!controller.signal.aborted && localStorage.getItem(sessionKey) === token) setResult({ pathname, state: "ready" });
    }).catch((error: unknown) => {
      if (!controller.signal.aborted && !(error instanceof TrackFlowError && error.status === 401)) {
        setResult({ pathname, state: "unavailable" });
      }
    });

    function onStorage(event: StorageEvent) {
      if ((event.key === sessionKey || event.key === null) && localStorage.getItem(sessionKey) !== token) {
        setResult(undefined);
        setAttempt((value) => value + 1);
      }
    }
    window.addEventListener("storage", onStorage);
    return () => {
      controller.abort();
      window.removeEventListener("storage", onStorage);
    };
  }, [attempt, pathname]);

  if (state === "checking") return <p role="status">Checking your session…</p>;
  if (state === "unavailable") return (
    <div className="feedback error" role="alert">
      <span>TrackFlow could not verify your session.</span>
      <button className="button secondary" onClick={() => {
        setResult(undefined);
        setAttempt((value) => value + 1);
      }}>Try again</button>
    </div>
  );

  return (
    <>
      <nav className="account-nav" aria-label="TrackFlow workspace">
        <Link href="/">Talent Pipeline</Link>
        <a href="/backoffice/">Backoffice</a>
        <Link href="/account/profile">Profile</Link>
        <button className="button secondary" onClick={logout}>Log out</button>
      </nav>
      {children}
    </>
  );
}
