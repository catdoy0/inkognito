"use client";

import { useState } from "react";

import { Turnstile } from "@marsidev/react-turnstile";
import { TURNSTILE_SITE_KEY } from "@/api/config";

import CommonInput from "../widgets/CommonInput";
import Modal from "./Modal";
import GoogleSignInButton from "../widgets/GoogleSignInButton";
import GoogleSignInButton2 from "../widgets/GoogleSignInButton2";

interface SignUpModalProps {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void | Promise<void>;
  header?: string;
  onGoogleCredential?: (credential: string) => void | Promise<void>;
  onGoogleError?: (message: string) => void;
  title?: string;
  description?: string;
  confirmLabel?: string;
  cancelLabel?: string;
}

export default function SignUpModal({
  open,
  onClose,
  onConfirm,
  onGoogleCredential,
  onGoogleError,
  title = "Create your account",
}: SignUpModalProps) {
  const [googleError, setGoogleError] = useState("");

  async function handleConfirm() {
    await onConfirm();
    onClose();
  }

  function handleGoogleError(message: string) {
    setGoogleError(message);
    onGoogleError?.(message);
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      label={title}
      className="modal-open bg-[#003636]!"
      large
    >
      {/* TODO */}
      <div className="mb-10 flex flex-col items-start justify-between dark:border-white/10">
        <h1 className="font-extrabold text-white">
          put-logo-here-later
        </h1>
      </div>

      <div className="flex flex-col gap-4">
        <CommonInput
          label="EMAIL ADDRESS"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          required
          labelClassName="text-[#3E9AD3]! font-extrabold!"
          inputClassName="text-white! bg-[#006363]/60 border-none"
        />

        <CommonInput
          label="PASSWORD"
          type="password"
          placeholder="*********"
          required
          labelClassName="text-[#3E9AD3]! font-extrabold!"
          inputClassName="text-white! bg-[#006363]/60 border-none"
        />

        <CommonInput
          label="CONFIRM PASSWORD"
          type="password"
          placeholder="*********"
          required
          labelClassName="text-[#3E9AD3]! font-extrabold!"
          inputClassName="text-white! bg-[#006363]/60 border-none"
        />

        {/* TODO: do turnstile function */}
      {TURNSTILE_SITE_KEY && 
          <Turnstile siteKey={TURNSTILE_SITE_KEY} />
        }

        {onGoogleCredential && (
          <>
            <div className="my-2 flex flex-row items-center gap-3 text-xs font-semibold text-white/60">
              <span className="h-px flex-1 bg-white/30" />
              OR SIGN UP WITH
              <span className="h-px flex-1 bg-white/30" />
            </div>

            <div className="flex flex-col gap-2 justify-center items-center">
              {/* <GoogleSignInButton2 */}
              {/*   onCredential={onGoogleCredential} */}
              {/*   onError={handleGoogleError} */}
              {/* /> */}

              <GoogleSignInButton
                onCredential={onGoogleCredential}
                onError={handleGoogleError}
                isDark={true}
                intent="signup"
              />
            </div>
          </>
        )}
        {googleError && <p role="alert" className="text-sm text-red-300">{googleError}</p>}

        <div className="flex gap-1 justify-end pt-4 text-white text-xs">
          <p className="">Already have an account? </p>
          <a>Sign In</a>
        </div>
      </div>

    </Modal>
  );
}
