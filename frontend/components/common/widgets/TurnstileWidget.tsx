"use client";

import { forwardRef } from "react";
import { Turnstile, type TurnstileInstance } from "@marsidev/react-turnstile";

import { TURNSTILE_SITE_KEY } from "@/api/config";

interface TurnstileWidgetProps {
  onSuccess: (token: string) => void;
  onExpire: () => void;
  onError: () => void;
}

const TurnstileWidget = forwardRef<TurnstileInstance | null, TurnstileWidgetProps>(
  function TurnstileWidget({ onSuccess, onExpire, onError }, ref) {
    if (!TURNSTILE_SITE_KEY) return null;

    return (
      <div className="flex justify-center">
        <Turnstile
          ref={ref}
          siteKey={TURNSTILE_SITE_KEY}
          onSuccess={onSuccess}
          onExpire={onExpire}
          onError={onError}
          options={{ theme: "auto" }}
        />
      </div>
    );
  },
);

export default TurnstileWidget;
