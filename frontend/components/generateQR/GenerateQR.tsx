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
  const [qrImageUrl, setQrImageUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function renderQr() {
      setQrImageUrl(null);
      setError(null);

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

    return () => {
      cancelled = true;
    };
  }, [qr.qr_token]);

  return (
    <section className="flex flex-col items-center gap-3 rounded-lg border p-4">
      <div className="text-center">
        <h2 className="text-base font-semibold">Scan to print</h2>
        <p className="text-sm text-muted-foreground">
          Scan this code at the printer kiosk.
        </p>
      </div>

      {error && (
        <p role="alert" className="text-sm text-red-600 dark:text-red-400">
          {error}
        </p>
      )}

      {!qrImageUrl && !error && (
        <div className="flex aspect-square w-full max-w-72 items-center justify-center rounded-lg border text-sm text-muted-foreground">
          Rendering QR code...
        </div>
      )}

      {qrImageUrl && (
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
        Expires at {formatExpiry(qr.qr_expires_at)}
      </p>
    </section>
  );
}
