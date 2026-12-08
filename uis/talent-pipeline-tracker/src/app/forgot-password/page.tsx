"use client";

import Link from "next/link";
import { useRef, useState, type FormEvent } from "react";
import { AccountField } from "@/components/account-fields";
import { requestPasswordReset, TrackFlowError } from "@/lib/trackflow-auth";

const confirmation = "If that address is registered, you'll receive a link shortly.";

export default function ForgotPasswordPage() {
  const [state, setState] = useState<"idle" | "sending" | "sent">("idle");
  const [emailError, setEmailError] = useState("");
  const requestLocked = useRef(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (requestLocked.current) return;
    requestLocked.current = true;
    const email = String(new FormData(event.currentTarget).get("email")).trim();
    setEmailError("");
    setState("sending");
    try {
      await requestPasswordReset(email);
      setState("sent");
    } catch (error) {
      if (error instanceof TrackFlowError && error.status === 422 && error.fields.email) {
        requestLocked.current = false;
        setEmailError("Enter a valid email address.");
        setState("idle");
      } else {
        setState("sent");
      }
    }
  }

  return (
    <section className="auth-card panel form-panel">
      <h1>Forgot your password?</h1>
      <form className="auth-form" method="post" onSubmit={submit}>
        <fieldset disabled={state !== "idle"}>
          <AccountField label="Email" name="email" type="email" autoComplete="email" required error={emailError} />
          <button className="button primary">{state === "sending" ? "Sending…" : "Send reset link"}</button>
        </fieldset>
      </form>
      {state === "sent" && <p className="feedback success" role="status">{confirmation}</p>}
      <Link href="/login">Back to sign in</Link>
    </section>
  );
}
