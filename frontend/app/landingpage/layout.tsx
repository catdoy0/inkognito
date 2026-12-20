"use client";

import { useCallback, useState } from "react";

import AuthModal, { type AuthModalMode } from "@/components/common/modals/authModal/AuthModal";
import LandingAuthContext from "@/app/landingpage/_components/LandingAuthContext";
import LandingFooter from "@/app/landingpage/_components/LandingFooter";
import LandingNavbar from "@/app/landingpage/_components/LandingNavbar";

export default function LandingLayout({ children }: LayoutProps<"/landingpage">) {
  const [isAuthOpen, setIsAuthOpen] = useState(false);
  const [authMode, setAuthMode] = useState<AuthModalMode>("signin");

  const openAuth = useCallback((mode: AuthModalMode) => {
    setAuthMode(mode);
    setIsAuthOpen(true);
  }, []);

  const closeAuth = useCallback(() => {
    setIsAuthOpen(false);
  }, []);

  const handleAuthenticated = useCallback(() => {
    setIsAuthOpen(false);
    window.location.assign("/dashboard");
  }, []);

  return (
    <LandingAuthContext.Provider value={openAuth}>
      <div className="min-h-screen bg-[#e7fbf8] pb-24 text-[#073f3e] transition-colors dark:bg-[#002f2e] dark:text-white md:pb-0">
        <LandingNavbar />
        <main>{children}</main>
        <LandingFooter />
      </div>

      {isAuthOpen && (
        <AuthModal
          open
          onClose={closeAuth}
          mode={authMode}
          onModeChange={setAuthMode}
          onAuthenticated={handleAuthenticated}
        />
      )}
    </LandingAuthContext.Provider>
  );
}
