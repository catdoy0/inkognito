"use client";

import { Minus, Plus } from "lucide-react";
import { useEffect, useRef, useState, type ChangeEvent } from "react";

import {
  generateQrPrintRequest,
  listPrintRequests,
  uploadFilePrintRequest,
} from "@/api/printRequest-api";
import CommonButton from "@/components/common/widgets/CommonButton";
import GenerateQR from "@/components/generateQR/GenerateQR";
import { Button } from "@/components/ui/button";
import type {
  ColorMode,
  PrintRequestQrRead,
  PrintRequestRead,
} from "@/types/printRequest";

const MIN_COPIES = 1;

const COLOR_OPTIONS: { value: ColorMode; label: string }[] = [
  { value: "COLOR", label: "Color" },
  { value: "BLACK_AND_WHITE", label: "Black & White" },
];

const COLOR_MODE_LABELS: Record<ColorMode, string> = {
  COLOR: "Color",
  BLACK_AND_WHITE: "Black & White",
};

function formatCentavos(amount: number) {
  return `₱${(amount / 100).toFixed(2)}`;
}

export default function TestPrintPage() {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [printRequest, setPrintRequest] = useState<PrintRequestRead | null>(null);
  const [qr, setQr] = useState<PrintRequestQrRead | null>(null);
  const [colorMode, setColorMode] = useState<ColorMode>("COLOR");
  const [copies, setCopies] = useState(MIN_COPIES);
  const [isLoadingDraft, setIsLoadingDraft] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [isGeneratingQr, setIsGeneratingQr] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let ignore = false;

    async function loadDraft() {
      try {
        const requests = await listPrintRequests("DRAFT");
        if (!ignore) setPrintRequest(requests[0] ?? null);
      } catch (caughtError) {
        if (!ignore) {
          setError(
            caughtError instanceof Error
              ? caughtError.message
              : "Could not load draft print request.",
          );
        }
      } finally {
        if (!ignore) setIsLoadingDraft(false);
      }
    }

    void loadDraft();

    return () => {
      ignore = true;
    };
  }, []);

  async function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";

    if (!file) return;

    setIsUploading(true);
    setError(null);

    try {
      const updatedRequest = await uploadFilePrintRequest(file, {
        printRequestId: printRequest?.id,
        colorMode,
        copies,
      });
      setPrintRequest(updatedRequest);
      setQr(null);
    } catch (caughtError) {
      setError(
        caughtError instanceof Error ? caughtError.message : "Could not upload file.",
      );
    } finally {
      setIsUploading(false);
    }
  }

  function handleCopiesChange(event: ChangeEvent<HTMLInputElement>) {
    const nextCopies = Number.parseInt(event.target.value, 10);
    if (Number.isNaN(nextCopies)) return;
    setCopies(Math.max(MIN_COPIES, nextCopies));
  }

  async function handleGenerateQr() {
    if (!printRequest) return;

    setIsGeneratingQr(true);
    setError(null);

    try {
      const generatedQr = await generateQrPrintRequest(printRequest.id);
      setQr(generatedQr);
      setPrintRequest((current) => {
        if (!current || current.id !== generatedQr.print_request_id) return current;
        return {
          ...current,
          status: generatedQr.status,
          total_cost_centavos: generatedQr.total_cost_centavos,
        };
      });
    } catch (caughtError) {
      setError(
        caughtError instanceof Error
          ? caughtError.message
          : "Could not generate QR code.",
      );
    } finally {
      setIsGeneratingQr(false);
    }
  }

  return (
    <main className="mx-auto flex w-full max-w-2xl flex-col gap-4">

      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
        className="hidden"
        onChange={handleFileChange}
      />

      <div className="flex flex-col w-full justify-center border-2 p-2 gap-2">

      <section className="rounded-lg border p-4">
        <h2 className="mb-1 text-base font-semibold">Upload options</h2>
        <p className="mb-4 text-sm text-muted-foreground">
          These options apply to the next file you upload. Existing files can be
          updated later.
        </p>

        <div className="flex flex-col gap-4">
          <div>
            <p className="mb-2 text-sm font-medium">Color mode</p>
            <div className="flex flex-wrap gap-2">
              {COLOR_OPTIONS.map((option) => (
                <Button
                  key={option.value}
                  type="button"
                  size="sm"
                  variant={colorMode === option.value ? "default" : "outline"}
                  disabled={isUploading}
                  aria-pressed={colorMode === option.value}
                  onClick={() => setColorMode(option.value)}
                >
                  {option.label}
                </Button>
              ))}
            </div>
          </div>

          <div>
            <p className="mb-2 text-sm font-medium">Copies</p>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                size="icon"
                variant="outline"
                aria-label="Decrease copies"
                disabled={isUploading || copies <= MIN_COPIES}
                onClick={() => setCopies((current) => Math.max(MIN_COPIES, current - 1))}
              >
                <Minus />
              </Button>
              <input
                type="number"
                min={MIN_COPIES}
                step={1}
                value={copies}
                disabled={isUploading}
                aria-label="Number of copies"
                onChange={handleCopiesChange}
                className="h-8 w-16 rounded-lg border border-input bg-background text-center text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:opacity-50"
              />
              <Button
                type="button"
                size="icon"
                variant="outline"
                aria-label="Increase copies"
                disabled={isUploading}
                onClick={() => setCopies((current) => current + 1)}
              >
                <Plus />
              </Button>
            </div>
          </div>
        </div>
      </section>
        <CommonButton
          type="button"
          disabled={isLoadingDraft || isUploading || isGeneratingQr}
          onClick={() => fileInputRef.current?.click()}
        >
          {isLoadingDraft ? "Loading..." : isUploading ? "Uploading..." : "Upload file"}
        </CommonButton>

      {printRequest && (
        <section className="rounded-lg border p-4">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              Request #{printRequest.id}
            </h2>
            <span className="text-xs font-medium text-muted-foreground">
              {printRequest.status}
            </span>
          </div>

          <p className="mb-4 text-sm">
            Total: <strong>{formatCentavos(printRequest.total_cost_centavos)}</strong>
          </p>

          <ul className="flex flex-col gap-2">
            {printRequest.files.map((file) => (
              <li
                key={file.id}
                className="flex items-start justify-between gap-4 rounded-md border p-3"
              >
                <div className="min-w-0">
                  <p className="break-all text-sm font-medium">
                    {file.original_filename}
                  </p>
                  <p className="text-sm text-muted-foreground">
                    {file.page_count} {file.page_count === 1 ? "page" : "pages"} ·{" "}
                    {file.copies} {file.copies === 1 ? "copy" : "copies"} ·{" "}
                    {COLOR_MODE_LABELS[file.color_mode]}
                  </p>
                </div>
                <span className="shrink-0 text-sm font-medium">
                  {formatCentavos(file.subtotal_cost_centavos)}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
      </div>

      <div className="flex flex-col w-full justify-center border-2 p-2">

      {qr && <GenerateQR qr={qr} />}

        <CommonButton
          type="button"
          disabled={!printRequest || isLoadingDraft || isUploading || isGeneratingQr}
          onClick={() => void handleGenerateQr()}
        >
          {isGeneratingQr
            ? "Generating QR..."
            : qr
              ? "Generate new QR"
              : "Generate QR"}
        </CommonButton>
      </div>

      {isLoadingDraft && (
        <p className="text-center text-sm text-muted-foreground">
          Loading draft request...
        </p>
      )}

      {error && (
        <p
          role="alert"
          className="rounded-lg border border-red-300 bg-red-50 p-3 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300"
        >
          {error}
        </p>
      )}

      {!isLoadingDraft && !printRequest && (
        <p className="text-center text-sm text-muted-foreground">
          No draft print request yet. Upload a file to start one.
        </p>
      )}


    </main>
  );
}
