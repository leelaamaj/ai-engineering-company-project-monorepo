import { AccessForm } from "@/components/access-form";

export default async function LoginPage({ searchParams }: PageProps<"/login">) {
  const { reset } = await searchParams;
  return <AccessForm passwordReset={reset === "success"} />;
}
