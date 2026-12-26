"use client";

import type { ReactNode } from "react";

import AuthShell from "./_components/AuthShell";
import SignInLeftPanel from "./_components/SignInLeftPanel";

export default function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <main className="flex min-h-screen">
      <SignInLeftPanel />
      <AuthShell>{children}</AuthShell>
    </main>
  );
}
