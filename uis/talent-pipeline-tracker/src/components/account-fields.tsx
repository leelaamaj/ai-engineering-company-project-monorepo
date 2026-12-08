import type { ComponentProps } from "react";
import type { FieldErrors, ProfileFields } from "@/lib/trackflow-auth";

export function AccountField({ label, error, name, ...props }: ComponentProps<"input"> & {
  label: string;
  name: string;
  error?: string;
}) {
  return (
    <div className="field">
      <label htmlFor={name}>{label}</label>
      <input id={name} name={name} aria-invalid={Boolean(error)} aria-describedby={error ? `${name}-error` : undefined} {...props} />
      {error && <span id={`${name}-error`} className="field-error" role="alert">{error}</span>}
    </div>
  );
}

export function readProfile(form: FormData): ProfileFields {
  return {
    name: String(form.get("name") ?? "").trim() || null,
    phone: String(form.get("phone") ?? "").trim() || null,
    address: String(form.get("address") ?? "").trim() || null,
  };
}

export function ProfileInputs({ profile, errors }: { profile?: ProfileFields; errors?: FieldErrors }) {
  return (
    <>
      <AccountField label="Name" name="name" autoComplete="name" defaultValue={profile?.name ?? ""} error={errors?.name} />
      <AccountField label="Phone" name="phone" type="tel" autoComplete="tel" defaultValue={profile?.phone ?? ""} error={errors?.phone} />
      <AccountField label="Address" name="address" autoComplete="street-address" defaultValue={profile?.address ?? ""} error={errors?.address} />
    </>
  );
}
