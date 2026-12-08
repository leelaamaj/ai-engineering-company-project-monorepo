import { PasswordForm } from "@/components/password-form";

export default async function ResetPasswordPage({ searchParams }: PageProps<"/reset-password">) {
  const { token } = await searchParams;
  return <PasswordForm resetToken={typeof token === "string" ? token : ""} />;
}
