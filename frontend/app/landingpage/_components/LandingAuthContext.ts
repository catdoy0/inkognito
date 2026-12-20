"use client";

import { createContext, useContext } from "react";

import type { AuthModalMode } from "@/components/common/modals/authModal/AuthModal";

type LandingAuthContextValue = (mode: AuthModalMode) => void;

const LandingAuthContext = createContext<LandingAuthContextValue | null>(null);

export function useLandingAuth() {
  return useContext(LandingAuthContext);
}

export default LandingAuthContext;
