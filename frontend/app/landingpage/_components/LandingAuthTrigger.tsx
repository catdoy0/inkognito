"use client";

import type { ReactNode } from "react";

import type { AuthModalMode } from "@/components/common/modals/authModal/AuthModal";
import { useLandingAuth } from "@/app/landingpage/_components/LandingAuthContext";

interface LandingAuthTriggerProps {
  mode: AuthModalMode;
  children: ReactNode;
  className: string;
}

export default function LandingAuthTrigger({ mode, children, className }: LandingAuthTriggerProps) {
  const openAuth = useLandingAuth();

  return (
    <button
      type="button"
      onClick={() => openAuth?.(mode)}
      className={className}
    >
      {children}
    </button>
  );
}
