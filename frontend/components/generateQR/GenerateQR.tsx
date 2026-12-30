"use client";

import Image from "next/image";
import QRCode from "qrcode";
import { useEffect, useState } from "react";

import type { PrintRequestQrRead } from "@/types/printRequest";

const QR_IMAGE_SIZE = 420;
const QR_IMAGE_MARGIN = 2;

interface GenerateQRProps {
  qr: PrintRequestQrRead;
}

function getExpiryTime(value: string) {
  const expiryTime = new Date(value).getTime();
  return Number.isNaN(expiryTime) ? 0 : expiryTime;
}

function formatExpiry(value: string) {
  const expiry = new Date(value);
  if (Number.isNaN(expiry.getTime())) return value;
  return expiry.toLocaleTimeString([], {
    hour: "numeric",
    minute: "2-digit",
    second: "2-digit",
  });
}

export default function GenerateQR({ qr }: GenerateQRProps) {
  return (
    <GenerateQRContent
      key={`${qr.qr_token}:${qr.qr_expires_at}`}
      qr={qr}
    />
  );
}

function GenerateQRContent({ qr }: GenerateQRProps) {
  const [qrImageUrl, setQrImageUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isExpired, setIsExpired] = useState(
    () => getExpiryTime(qr.qr_expires_at) <= Date.now(),
  );

  useEffect(() => {
    let cancelled = false;
    const expiresAt = getExpiryTime(qr.qr_expires_at);
    const remainingTime = expiresAt - Date.now();

    if (remainingTime <= 0) return;

    async function renderQr() {
      try {
        const dataUrl = await QRCode.toDataURL(qr.qr_token, {
          errorCorrectionLevel: "M",
          margin: QR_IMAGE_MARGIN,
          width: QR_IMAGE_SIZE,
        });
        if (!cancelled) setQrImageUrl(dataUrl);
      } catch {
        if (!cancelled) setError("Could not render QR code.");
      }
    }

    void renderQr();

    const expiryTimer = window.setTimeout(() => {
      cancelled = true;
      setQrImageUrl(null);
      setIsExpired(true);
    }, remainingTime);

    return () => {
      cancelled = true;
      window.clearTimeout(expiryTimer);
    };
  }, [qr.qr_token, qr.qr_expires_at]);

  return (
    <section className="flex flex-col items-center gap-3 rounded-lg border p-4">
      <div className="text-center">
        <h2 className="text-base font-semibold">Scan to print</h2>
        <p className="text-sm text-muted-foreground">
          Scan this code at the printer kiosk.
        </p>
      </div>

      {isExpired && (
        <div className="flex aspect-square w-full max-w-72 flex-col items-center justify-center gap-1 rounded-lg border border-dashed p-4 text-center">
          <p className="font-medium">QR code expired</p>
        </div>
      )}

      {!isExpired && error && (
        <p role="alert" className="text-sm text-red-600 dark:text-red-400">
          {error}
        </p>
      )}

      {!isExpired && !qrImageUrl && !error && (
        <div className="flex aspect-square w-full max-w-72 items-center justify-center rounded-lg border text-sm text-muted-foreground">
          Rendering QR code...
        </div>
      )}

      {!isExpired && qrImageUrl && (
        <Image
          src={qrImageUrl}
          alt={`QR code for print request #${qr.print_request_id}`}
          width={QR_IMAGE_SIZE}
          height={QR_IMAGE_SIZE}
          unoptimized
          className="h-auto w-full max-w-72 rounded-lg bg-white p-2"
        />
      )}

      <p className="text-xs text-muted-foreground">
        {isExpired ? "Expired at" : "Expires at"} {formatExpiry(qr.qr_expires_at)}
      </p>
    </section>
  );
}
