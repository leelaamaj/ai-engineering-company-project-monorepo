"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { ProfileInputs, readProfile } from "@/components/account-fields";
import { getIdentity, saveProfile, type Identity } from "@/lib/trackflow-auth";

export default function ProfilePage() {
  const [identity, setIdentity] = useState<Identity>();
  const [loadingError, setLoadingError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [pending, setPending] = useState(false);
  const [feedback, setFeedback] = useState<{ text: string; success: boolean }>();

  useEffect(() => {
    const controller = new AbortController();
    getIdentity(controller.signal).then(setIdentity).catch(() => {
      if (!controller.signal.aborted) setLoadingError(true);
    });
    return () => controller.abort();
  }, [attempt]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const profile = readProfile(new FormData(event.currentTarget));
    setPending(true);
    setFeedback(undefined);
    try {
      await saveProfile(profile);
      setFeedback({ text: "Profile saved.", success: true });
    } catch {
      setFeedback({ text: "Your profile could not be saved. Try again.", success: false });
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="auth-card panel form-panel">
      <h1>Your profile</h1>
      {loadingError && <p role="alert">Your profile could not be loaded. <button className="button secondary" onClick={() => { setLoadingError(false); setAttempt((value) => value + 1); }}>Try again</button></p>}
      {!identity && !loadingError && <p role="status">Loading profile…</p>}
      {identity && (
        <>
          <p className="subtitle">{identity.email}</p>
          <form className="auth-form" method="post" onSubmit={submit}>
            <fieldset disabled={pending}>
              <ProfileInputs profile={identity.profile} />
              <button className="button primary">{pending ? "Saving…" : "Save profile"}</button>
            </fieldset>
          </form>
          <Link href="/account/change-password">Change password</Link>
          {feedback && <p className={feedback.success ? "feedback success" : "feedback error"} role={feedback.success ? "status" : "alert"}>{feedback.text}</p>}
        </>
      )}
    </section>
  );
}
