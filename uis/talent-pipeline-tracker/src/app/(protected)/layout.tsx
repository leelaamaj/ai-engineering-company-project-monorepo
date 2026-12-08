import type { ReactNode } from "react";
import { SessionGuard } from "@/components/session-guard";

export default function ProtectedLayout({ children }: { children: ReactNode }) {
  return <SessionGuard>{children}</SessionGuard>;
}
