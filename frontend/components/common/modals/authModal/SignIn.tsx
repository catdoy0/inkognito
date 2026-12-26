"use client";

import { ArrowRight } from "lucide-react";
import { useRef, useState, type FormEvent } from "react";

import { TURNSTILE_SITE_KEY } from "@/api/config";
import CommonButton from "@/components/common/widgets/CommonButton";
import CommonInput from "@/components/common/widgets/CommonInput";
import GoogleSignInButton from "@/components/common/widgets/GoogleSignInButton";
import TurnstileWidget from "@/components/common/widgets/TurnstileWidget";
import { useTheme } from "@/context/ThemeContext";
import { signIn, signInWithGoogle } from "@/reduxStore/authSlice";
import { useAppDispatch } from "@/reduxStore/hooks";
import { TurnstileInstance } from "@marsidev/react-turnstile";

export interface SignInProps {
  onAuthenticated: () => void;
  onSubmitOverride?: () => void | Promise<void>;
  onGoogleCredential?: (credential: string) => void | Promise<void>;
  onGoogleError?: (message: string) => void;
}

function getErrorMessage(cause: unknown, fallback: string) {
  if (typeof cause === "string") return cause;
  return cause instanceof Error ? cause.message : fallback;
}

export default function SignIn({
  onAuthenticated,
  onSubmitOverride,
  onGoogleCredential,
  onGoogleError,
}: SignInProps) {
  const dispatch = useAppDispatch();
  const { isDark } = useTheme();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const [turnstileToken, setTurnstileToken] = useState("");
  const turnstileRequired = Boolean(TURNSTILE_SITE_KEY);
  const turnstileRef = useRef<TurnstileInstance | null>(null);

  const googleEnabled = Boolean(process.env.GOOGLE_CLIENT_ID) || Boolean(onGoogleCredential);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    if (turnstileRequired && !turnstileToken) {
      setError("Please complete the security check.");
      return;
    }

    setSubmitting(true);
    try {
      if (onSubmitOverride) {
        await onSubmitOverride();
        onAuthenticated();
        return;
      }

      await dispatch(signIn({ email: email.trim(), password, turnstileToken })).unwrap();
      onAuthenticated();
    } catch (cause) {
      setTurnstileToken("");
      turnstileRef.current?.reset();
      setError(getErrorMessage(cause, "Unable to sign in. Please try again."));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleGoogleCredential(credential: string) {
    setError("");
    setSubmitting(true);

    try {
      if (onGoogleCredential) {
        await onGoogleCredential(credential);
        return;
      }

      await dispatch(signInWithGoogle(credential)).unwrap();
      onAuthenticated();
    } catch (cause) {
      setError(getErrorMessage(cause, "Google sign-in failed. Please try again."));
    } finally {
      setSubmitting(false);
    }
  }

  function handleGoogleError(message: string) {
    setError(message);
    onGoogleError?.(message);
  }

  return (
    <form onSubmit={handleSubmit} className="">
      <div className="flex flex-col gap-4">
        <CommonInput
          id="signin-email"
          label="EMAIL ADDRESS"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          required
          value={email}
          onChange={(event) => {
            setEmail(event.target.value);
            setError("");
          }}
          labelClassName="text-white font-extrabold!"
          inputClassName="text-black! bg-white/80 dark:text-white! dark:bg-white/15 border-none font-bold"
        />

        <CommonInput
          id="signin-password"
          label="PASSWORD"
          type="password"
          autoComplete="current-password"
          placeholder="*********"
          required
          value={password}
          onChange={(event) => {
            setPassword(event.target.value);
            setError("");
          }}
          labelClassName="text-white font-extrabold!"
          inputClassName="text-black! bg-white/80 dark:text-white! dark:bg-white/15 border-none font-bold"
        />

        <TurnstileWidget
          ref={turnstileRef}
          onSuccess={setTurnstileToken}
          onExpire={() => setTurnstileToken("")}
          onError={() => {
            setTurnstileToken("");
            setError("The security check failed. Please try again.");
          }}
        />
      </div>

      <div className="flex flex-col items-center gap-2 pt-4">
        {error && <p role="alert" className="text-sm font-bold text-red-400">{error}</p>}
        <div className="flex justify-center p-2">
          <CommonButton
            type="submit"
            disabled={submitting}
            className="h-11 w-90 rounded-lg px-9 text-sm font-extrabold"
          >
            {submitting
              ? "Signing in…"
              : <>Sign in <ArrowRight aria-hidden="true" className="size-4" /></>}
          </CommonButton>
        </div>
      </div>

      {googleEnabled && (
        <>
          <div className="my-2 flex flex-row items-center gap-3 text-xs font-semibold text-white/60">
            <span className="h-px flex-1 bg-white/30" />
            OR SIGN IN WITH
            <span className="h-px flex-1 bg-white/30" />
          </div>
          <GoogleSignInButton
            onCredential={handleGoogleCredential}
            onError={handleGoogleError}
            //disabled={submitting || (turnstileRequired && !turnstileToken)}
            disabled={submitting}
            isDark={isDark}
            intent="signin"
          />
        </>
      )}
    </form>
  );
}
