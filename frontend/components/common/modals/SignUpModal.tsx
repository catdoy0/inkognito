"use client";

import { useState } from "react";

import { Turnstile } from "@marsidev/react-turnstile";
import { TURNSTILE_SITE_KEY } from "@/api/config";

import CommonInput from "../widgets/CommonInput";
import Modal from "./Modal";
import GoogleSignInButton from "../widgets/GoogleSignInButton";
import GoogleSignInButton2 from "../widgets/GoogleSignInButton2";
import Logo1 from "@/components/landingpage/Logo1";
import DecorativeBand from "@/components/landingpage/decorative/DecorativeBand";
import DecorativeOrb from "@/components/landingpage/decorative/DecorativeOrb";

interface SignUpModalProps {
  open: boolean;
  onClose: () => void;
  onConfirm: () => void | Promise<void>;
  onGoogleCredential?: (credential: string) => void | Promise<void>;
  onGoogleError?: (message: string) => void;
  title?: string;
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
      className="modal-open isolate bg-gradient-to-br from-[#0bbdb6] via-[#078f8e] to-[#087b7c] p-6 dark:from-[#075b5a] dark:via-[#064c4c] dark:to-[#033b3d]"
      large
    >
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden rounded-2xl">
        <DecorativeOrb className="absolute -right-10 top-4 size-72 bg-[#006e6d]/25 sm:right-0 sm:size-96" />
        <DecorativeOrb className="absolute right-[22%] top-0 size-44 bg-cyan-200/20 sm:size-56" />
        <DecorativeBand className="absolute -bottom-44 left-[48%] h-72 w-[48rem] rotate-[-12deg] bg-cyan-300/20" />
      </div>

      <div className="relative z-10">
        <div className="mb-10 flex flex-col items-start justify-between text-white">
          <Logo1 />
        </div>

        <div className="flex flex-col gap-4">
          <CommonInput
            label="EMAIL ADDRESS"
            type="email"
            autoComplete="email"
            placeholder="you@example.com"
            required
            labelClassName="text-white font-extrabold!"
            inputClassName="text-black! bg-white/95 border-none"
          />

          <CommonInput
            label="PASSWORD"
            type="password"
            placeholder="*********"
            required
            labelClassName="text-white font-extrabold!"
            inputClassName="text-black! bg-white/95 border-none"
          />

          <CommonInput
            label="CONFIRM PASSWORD"
            type="password"
            placeholder="*********"
            required
            labelClassName="text-white font-extrabold!"
            inputClassName="text-black! bg-white/95 border-none"
          />

          {/* TODO: do turnstile function */}
          {TURNSTILE_SITE_KEY && <Turnstile siteKey={TURNSTILE_SITE_KEY} />}

          {onGoogleCredential && (
            <>
              <div className="my-2 flex flex-row items-center gap-3 text-xs font-semibold text-white/60">
                <span className="h-px flex-1 bg-white/30" />
                OR SIGN UP WITH
                <span className="h-px flex-1 bg-white/30" />
              </div>

              <div className="flex flex-col items-center justify-center gap-2">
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

          <div className="flex justify-end gap-1 pt-4 text-xs text-white">
            <p>Already have an account? </p>
            <a>Sign In</a>
          </div>
        </div>
      </div>
    </Modal>
  );
}
