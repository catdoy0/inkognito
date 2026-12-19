import type { ReactNode } from "react";

import LandingFooter from "@/components/landingpage/LandingFooter";
import LandingHeader from "@/components/landingpage/LandingHeader";

export default function LandingPageShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen bg-[#e7fbf8] pb-24 text-[#073f3e] transition-colors dark:bg-[#002f2e] dark:text-white md:pb-0">
      <LandingHeader />
      <main>{children}</main>
      <LandingFooter />
    </div>
  );
}
