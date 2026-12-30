"use client";

import { useEffect, useRef } from "react";

import { waitForClaimPrintRequest } from "@/api/printRequest-api";
import type { PrintRequestClaimWaitRead } from "@/types/printRequest";

const DEFAULT_WAIT_TIMEOUT_SECONDS = 25;

interface UseWaitForClaimOptions {
  printRequestId: number | null;
  qrToken: string | null;
  enabled: boolean;
  timeoutSeconds?: number;
  onClaimed?: (result: PrintRequestClaimWaitRead) => void;
  onExpired?: (result: PrintRequestClaimWaitRead) => void;
  onError?: (message: string) => void;
}

export default function useWaitForClaim({
  printRequestId,
  qrToken,
  enabled,
  timeoutSeconds = DEFAULT_WAIT_TIMEOUT_SECONDS,
  onClaimed,
  onExpired,
  onError,
}: UseWaitForClaimOptions) {
  const callbacksRef = useRef({ onClaimed, onExpired, onError });

  useEffect(() => {
    callbacksRef.current = { onClaimed, onExpired, onError };
  }, [onClaimed, onExpired, onError]);

  useEffect(() => {
    const requestId = printRequestId;
    if (!enabled || requestId === null || qrToken === null) return;

    const controller = new AbortController();
    let cancelled = false;

    async function pollForClaim(activeRequestId: number) {
      while (!cancelled && !controller.signal.aborted) {
        try {
          const result = await waitForClaimPrintRequest(activeRequestId, {
            timeoutSeconds,
            signal: controller.signal,
          });

          if (cancelled || controller.signal.aborted) return;

          if (result.claimed) {
            callbacksRef.current.onClaimed?.(result);
            return;
          }

          if (result.expired) {
            callbacksRef.current.onExpired?.(result);
            return;
          }

          if (!result.timed_out) {
            callbacksRef.current.onError?.(
              "Print request is no longer waiting for a QR scan.",
            );
            return;
          }
        } catch (caughtError) {
          if (cancelled || controller.signal.aborted) return;
          callbacksRef.current.onError?.(
            caughtError instanceof Error
              ? caughtError.message
              : "Could not wait for QR scan.",
          );
          return;
        }
      }
    }

    void pollForClaim(requestId);

    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [enabled, printRequestId, qrToken, timeoutSeconds]);
}
