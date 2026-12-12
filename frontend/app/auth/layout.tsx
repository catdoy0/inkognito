"use client";

import type { ReactNode } from "react";

import AuthShell from "./_components/AuthShell";
import RedirectSignedInUser from "./_components/RedirectSignedInUser";
import SignInLeftPanel from "./_components/SignInLeftPanel";

export default function AuthLayout({ children }: { children: ReactNode }) {
  const layout = (
    <main className="flex min-h-screen">
      <SignInLeftPanel />
      <AuthShell>
        <RedirectSignedInUser>{children}</RedirectSignedInUser>
      </AuthShell>
    </main>
  );

  return layout;
}
