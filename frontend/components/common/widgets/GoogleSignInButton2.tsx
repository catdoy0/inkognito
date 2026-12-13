"use client";

import { GoogleLogin } from "@react-oauth/google";

import CommonButton from "./CommonButton";
import GoogleLogo from "./GoogleLogo";

interface GoogleSignInButton2Props {
  onCredential: (credential: string) => void;
  onError: (message: string) => void;
  submitting?: boolean;
  label?: string;
}

export default function GoogleSignInButton2({
  onCredential,
  onError,
  submitting = false,
  label = "Sign up with Google",
}: GoogleSignInButton2Props) {
  return (
    <div className="relative">
      <CommonButton
        type="button"
        variant="outline"
        disabled={submitting}
        className="pointer-events-none bg-[#004C4C] text-white flex items-center justify-center gap-2"
      >
        <GoogleLogo size={16} /> {label}
      </CommonButton>

      <div
        className={`absolute inset-0 flex items-center justify-center ${
          submitting ? "pointer-events-none" : ""
        }`}
        style={{ colorScheme: "light" }}
      >
        <GoogleLogin
          onSuccess={({ credential }) => {
            if (credential) onCredential(credential);
            else onError("Google sign-in failed. Please try again.");
          }}
          onError={() => onError("Google sign-in failed. Please try again.")}
          size="large"
          text="signin_with"
          shape="rectangular"
          width="360"
          use_fedcm_for_button
          auto_select
          containerProps={{ style: { opacity: 0 } }}
        />
      </div>
    </div>
  );
}
