"use client";

import type { ReactNode } from "react";

import type { AuthModalMode } from "@/components/common/modals/authModal/AuthModal";
import { useLandingAuth } from "@/app/landingpage/_components/LandingAuthContext";
import CommonButton from "@/components/common/widgets/CommonButton";

interface LandingAuthTriggerProps {
  mode: AuthModalMode;
  children: ReactNode;
  className: string;
}

export default function LandingAuthTrigger({ mode, children, className }: LandingAuthTriggerProps) {
  const openAuth = useLandingAuth();

  return (
    <CommonButton
      type="button"
      variant="none"
      onClick={() => openAuth?.(mode)}
      className={`${ className } cursor-pointer`}
    >
      {children}
    </CommonButton>
  );
}
