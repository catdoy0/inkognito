"use client";

import { Turnstile } from "@marsidev/react-turnstile";

import { TURNSTILE_SITE_KEY } from "@/api/config";

interface TurnstileWidgetProps {
  onSuccess: (token: string) => void;
  onExpire: () => void;
  onError: () => void;
}

export default function TurnstileWidget({
  onSuccess,
  onExpire,
  onError,
}: TurnstileWidgetProps) {
  if (!TURNSTILE_SITE_KEY) return null;

  return (
    <div className="flex justify-center">
      <Turnstile
        siteKey={TURNSTILE_SITE_KEY}
        onSuccess={onSuccess}
        onExpire={onExpire}
        onError={onError}
        options={{ theme: "auto" }}
      />
    </div>
  );
}
