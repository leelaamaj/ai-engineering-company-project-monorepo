"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { AccountField, ProfileInputs, readProfile } from "@/components/account-fields";
import { register, signIn, TrackFlowError, type FieldErrors } from "@/lib/trackflow-auth";

export function AccessForm({ create = false, passwordReset = false }: {
  create?: boolean;
  passwordReset?: boolean;
}) {
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const [fields, setFields] = useState<FieldErrors>({});

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email")).trim();
    const password = String(form.get("password"));
    setPending(true);
    setMessage("");
    setFields({});
    let created = false;
    try {
      if (create) {
        await register(email, password, readProfile(form));
        created = true;
      }
      await signIn(email, password);
      window.location.replace("/");
    } catch (error) {
      if (created) {
        setMessage("Your account was created. Use the sign-in link below to continue.");
      } else if (error instanceof TrackFlowError && create && error.status === 409) {
        setFields({ email: error.message });
      } else if (error instanceof TrackFlowError && create && Object.keys(error.fields).length) {
        setFields(error.fields);
      } else if (error instanceof TrackFlowError && error.status === 401) {
        setMessage("The email or password is incorrect.");
      } else {
        setMessage("TrackFlow could not complete the request. Try again.");
      }
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="auth-card panel form-panel">
      <h1>{create ? "Create your account" : "Sign in"}</h1>
      {passwordReset && <p className="feedback success small-message" role="status">Password reset. Sign in with your new password.</p>}
      <form className="auth-form" method="post" onSubmit={submit}>
        {message && <p role="alert" className="feedback error">{message}</p>}
        <fieldset disabled={pending}>
          <AccountField label="Email" type="email" name="email" autoComplete="email" required error={fields.email} />
          <AccountField label="Password" type="password" name="password" autoComplete={create ? "new-password" : "current-password"} required error={fields.password} />
          {create && <ProfileInputs errors={fields} />}
          <button className="button primary">{pending ? "Please wait…" : create ? "Create account" : "Sign in"}</button>
        </fieldset>
      </form>
      <p className="small-message"><Link href={create ? "/login" : "/register"}>{create ? "Sign in" : "Create an account"}</Link></p>
      {!create && <p className="small-message"><Link href="/forgot-password">Forgot your password?</Link></p>}
    </section>
  );
}
