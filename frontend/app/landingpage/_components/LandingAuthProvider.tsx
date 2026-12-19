"use client";

import { createContext, useCallback, useContext, useMemo, useState } from "react";
import type { ReactNode } from "react";

import AuthModal from "@/components/common/modals/authModal/AuthModal";
import SignIn from "@/components/common/modals/authModal/SignIn";
import SignUp from "@/components/common/modals/authModal/SignUp";
import type { AuthModalMode } from "@/components/common/modals/authModal/AuthModal";

interface LandingAuthContextValue {
  openAuth: (mode: AuthModalMode) => void;
}

const LandingAuthContext = createContext<LandingAuthContextValue | null>(null);

export default function LandingAuthProvider({ children }: { children: ReactNode }) {
  const [isOpen, setIsOpen] = useState(false);
  const [mode, setMode] = useState<AuthModalMode>("signin");

  const openAuth = useCallback((nextMode: AuthModalMode) => {
    setMode(nextMode);
    setIsOpen(true);
  }, []);

  const closeAuth = useCallback(() => {
    setIsOpen(false);
  }, []);

  const handleAuthenticated = useCallback(() => {
    setIsOpen(false);
    window.location.assign("/dashboard");
  }, []);

  const value = useMemo(() => ({ openAuth }), [openAuth]);

  return (
    <LandingAuthContext.Provider value={value}>
      {children}
      {isOpen && (
        <AuthModal
          open
          onClose={closeAuth}
          mode={mode}
          onModeChange={setMode}
        >
          {mode === "signup" ? (
            <SignUp onAuthenticated={handleAuthenticated} />
          ) : (
            <SignIn onAuthenticated={handleAuthenticated} />
          )}
        </AuthModal>
      )}
    </LandingAuthContext.Provider>
  );
}

export function useLandingAuth() {
  return useContext(LandingAuthContext);
}
