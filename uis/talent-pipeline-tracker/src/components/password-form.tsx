"use client";

import Link from "next/link";
import { useRef, useState, type FormEvent } from "react";
import { AccountField } from "@/components/account-fields";
import { changePassword, resetPassword, TrackFlowError } from "@/lib/trackflow-auth";

export function PasswordForm({ resetToken }: { resetToken?: string }) {
  const recovery = resetToken !== undefined;
  const [pending, setPending] = useState(false);
  const [passwordError, setPasswordError] = useState("");
  const [confirmationError, setConfirmationError] = useState("");
  const [message, setMessage] = useState("");
  const [success, setSuccess] = useState(false);
  const [invalidLink, setInvalidLink] = useState(recovery && !resetToken);
  const requestLocked = useRef(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (requestLocked.current) return;

    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const password = String(form.get("new_password"));
    const length = new TextEncoder().encode(password).length;
    setSuccess(false);
    setMessage("");
    setPasswordError("");
    setConfirmationError("");
    if (length < 8 || length > 72 || password.includes("\0")) {
      setPasswordError("Use a password between 8 and 72 UTF-8 bytes without NUL characters.");
      return;
    }
    if (password !== form.get("confirmation")) {
      setConfirmationError("The passwords do not match.");
      return;
    }
    requestLocked.current = true;
    setPending(true);
    try {
      if (resetToken) {
        await resetPassword(resetToken, password);
        window.location.replace("/login?reset=success");
        return;
      }
      await changePassword(String(form.get("current_password")), password);
      formElement.reset();
      setSuccess(true);
      setMessage("Password changed.");
    } catch (error) {
      if (error instanceof TrackFlowError && error.status === 400 && recovery) {
        setInvalidLink(true);
      } else if (error instanceof TrackFlowError) {
        setMessage(error.message);
      } else {
        setMessage("TrackFlow could not complete the request. Try again.");
      }
    } finally {
      requestLocked.current = false;
      setPending(false);
    }
  }

  return (
    <section className="auth-card panel form-panel">
      <h1>{recovery ? "Reset your password" : "Change your password"}</h1>
      {invalidLink ? (
        <div className="small-message">
          <p className="feedback error" role="alert">This reset link is invalid or has expired.</p>
          <Link href="/forgot-password">Request a new reset link</Link>
        </div>
      ) : (
        <form className="auth-form" method="post" onSubmit={submit}>
          {message && <p className={success ? "feedback success" : "feedback error"} role={success ? "status" : "alert"}>{message}</p>}
          <fieldset disabled={pending}>
            {!recovery && <AccountField label="Current password" name="current_password" type="password" autoComplete="current-password" required />}
            <AccountField label="New password" name="new_password" type="password" autoComplete="new-password" required error={passwordError} />
            <AccountField label="Confirm new password" name="confirmation" type="password" autoComplete="new-password" required error={confirmationError} />
            <button className="button primary">{pending ? "Saving…" : recovery ? "Reset password" : "Change password"}</button>
          </fieldset>
        </form>
      )}
    </section>
  );
}
