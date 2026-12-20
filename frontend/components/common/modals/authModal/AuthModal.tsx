"use client";

import DecorativeBand from "@/app/landingpage/_components/decorative/DecorativeBand";
import DecorativeOrb from "@/app/landingpage/_components/decorative/DecorativeOrb";
import Logo1 from "@/app/landingpage/_components/Logo1";
import SignIn from "@/components/common/modals/authModal/SignIn";
import SignUp from "@/components/common/modals/authModal/SignUp";

import Modal from "../Modal";

export type AuthModalMode = "signin" | "signup";

interface AuthModalProps {
  open: boolean;
  onClose: () => void;
  mode: AuthModalMode;
  onModeChange: (mode: AuthModalMode) => void;
  onAuthenticated: () => void;
  onSubmitOverride?: () => void | Promise<void>;
  onGoogleCredential?: (credential: string) => void | Promise<void>;
  onGoogleError?: (message: string) => void;
  title?: string;
}

export default function AuthModal({
  open,
  onClose,
  mode,
  onModeChange,
  onAuthenticated,
  onSubmitOverride,
  onGoogleCredential,
  onGoogleError,
  title,
}: AuthModalProps) {
  const isSignUp = mode === "signup";
  const formProps = {
    onAuthenticated,
    onSubmitOverride,
    onGoogleCredential,
    onGoogleError,
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      label={title ?? (isSignUp ? "Create your account" : "Sign in to your account")}
      className="modal-open bg-gradient-to-br from-[#0bbdb6] via-[#078f8e] to-[#087b7c] p-9 dark:from-[#075b5a] dark:via-[#064c4c] dark:to-[#033b3d]"
      large
    >

      <div aria-hidden="true" className="pointer-events-none fixed inset-0 overflow-hidden  rounded-2xl">
        <DecorativeOrb className="absolute -right-10 top-4 size-72 bg-[#006e6d]/25 sm:right-0 sm:size-96" />
        <DecorativeOrb className="absolute right-[22%] top-0 size-44 bg-cyan-200/20 sm:size-56" />
        <DecorativeBand className="absolute top-88 right-[48%] h-42 w-[48rem] rotate-[-12deg] bg-cyan-300/20" />
      </div>

      <div className="relative z-10">
        <div className="mb-10 flex flex-col items-start justify-between text-white">
          <Logo1 />
        </div>

        {isSignUp ? <SignUp {...formProps} /> : <SignIn {...formProps} />}

        <div className="flex justify-end gap-1 pt-4 text-xs text-white">
          {isSignUp ? (
            <>
              <span>Already have an account?</span>
              <button
                type="button"
                onClick={() => onModeChange("signin")}
                className="font-bold underline underline-offset-2 cursor-pointer active:scale-95 transition-transform"
              >
                Sign In
              </button>
            </>
          ) : (
            <>
              <span>Don’t have an Inkognito account?</span>
              <button
                type="button"
                onClick={() => onModeChange("signup")}
                className="font-bold underline underline-offset-2 cursor-pointer active:scale-95 transition-transform"
              >
                Create a Free Account
              </button>
            </>
          )}
        </div>
      </div>
    </Modal>
  );
}
