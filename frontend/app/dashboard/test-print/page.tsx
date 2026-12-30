"use client";

import { Minus, Plus, Trash } from "lucide-react";
import { useEffect, useRef, useState, type ChangeEvent } from "react";

import {
  deleteFilePrintRequest,
  generateQrPrintRequest,
  getPrintRequest,
  listPrintRequests,
  updateFilePrintRequest,
  uploadFilePrintRequest,
} from "@/api/printRequest-api";
import CommonButton from "@/components/common/widgets/CommonButton";

import GenericMessageModal from "@/components/common/modals/GenericMessageModal";
import AreYouSureModal from "@/components/common/modals/AreYouSureModal";

import GenerateQR from "@/components/generateQR/GenerateQR";
import useWaitForClaim from "@/hooks/useWaitForClaim";
import { Button } from "@/components/ui/button";
import type {
  ColorMode,
  FileRecordRead,
  PrintRequestClaimWaitRead,
  PrintRequestQrRead,
  PrintRequestRead,
} from "@/types/printRequest";

const MIN_COPIES = 1;
const FILE_UPDATE_DEBOUNCE_MS = 500;

interface FileUpdatePayload {
  copies?: number;
  colorMode?: ColorMode;
}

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

function applyLocalFileUpdate(
  file: FileRecordRead,
  update: FileUpdatePayload,
): FileRecordRead {
  return {
    ...file,
    ...(update.copies !== undefined ? { copies: update.copies } : {}),
    ...(update.colorMode !== undefined ? { color_mode: update.colorMode } : {}),
  };
}

function getClaimModalContent(result: PrintRequestClaimWaitRead) {
  if (result.status === "COMPLETED") {
    return {
      title: "Printing completed",
      description: `Print request #${result.print_request_id} was scanned and completed.`,
    };
  }
  if (result.status === "CANCELLED") {
    return {
      title: "Printing cancelled",
      description: `Print request #${result.print_request_id} was scanned, but printing was cancelled.`,
    };
  }
  return {
    title: "QR code scanned",
    description: `Print request #${result.print_request_id} was claimed by the printer kiosk and is now printing.`,
  };
}

export default function TestPrintPage() {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [printRequest, setPrintRequest] = useState<PrintRequestRead | null>(null);
  const [qr, setQr] = useState<PrintRequestQrRead | null>(null);
  const [colorMode, setColorMode] = useState<ColorMode>("COLOR");
  const [copies, setCopies] = useState(MIN_COPIES);
  const [isLoadingRequest, setIsLoadingRequest] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [isGeneratingQr, setIsGeneratingQr] = useState(false);
  const [isSavingFiles, setIsSavingFiles] = useState(false);
  const [isDeletingFile, setIsDeletingFile] = useState(false);
  const [hasUnsavedFileChanges, setHasUnsavedFileChanges] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [areYouSureModalOpen, setAreYouSureModalOpen] = useState(false);
  const [filePendingDelete, setFilePendingDelete] = useState<FileRecordRead | null>(
    null,
  );

  const [genericMessageModalOpen, setGenericMessageModalOpen] = useState(false);
  const [genericMessageModalTitle, setGenericMessageModalTitle] = useState("");
  const [genericMessageModalDescription, setGenericMessageModalDescription] = useState("");


  const pendingFileUpdatesRef = useRef<Map<number, FileUpdatePayload>>(new Map());
  const updateTimerRef = useRef<number | null>(null);
  const isSavingFilesRef = useRef(false);

  useEffect(() => {
    let ignore = false;

    async function loadActiveRequest() {
      try {
        const [drafts, readyRequests] = await Promise.all([
          listPrintRequests("DRAFT"),
          listPrintRequests("READY"),
        ]);
        const activeRequests = [...drafts, ...readyRequests].sort(
          (first, second) => second.id - first.id,
        );
        if (!ignore) setPrintRequest(activeRequests[0] ?? null);
      } catch (caughtError) {
        if (!ignore) {
          setError(
            caughtError instanceof Error
              ? caughtError.message
              : "Could not load active print request.",
          );
        }
      } finally {
        if (!ignore) setIsLoadingRequest(false);
      }
    }

    void loadActiveRequest();

    return () => {
      ignore = true;
    };
  }, []);

  useEffect(() => {
    return () => {
      if (updateTimerRef.current !== null) {
        window.clearTimeout(updateTimerRef.current);
      }
    };
  }, []);

  useWaitForClaim({
    printRequestId: qr?.print_request_id ?? null,
    qrToken: qr?.qr_token ?? null,
    enabled: Boolean(qr),
    onClaimed: (result) => {
      setPrintRequest((current) => {
        if (!current || current.id !== result.print_request_id) return current;
        return {
          ...current,
          status: result.status,
          total_cost_centavos: result.total_cost_centavos,
        };
      });

      const message = getClaimModalContent(result);
      setGenericMessageModalTitle(message.title);
      setGenericMessageModalDescription(message.description);
      setGenericMessageModalOpen(true);
      setQr(null);
    },
    onExpired: (result) => {
      setPrintRequest((current) => {
        if (!current || current.id !== result.print_request_id) return current;
        return {
          ...current,
          status: result.status,
        };
      });
    },
    onError: (message) => setError(message),
  });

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

  function handleFileCopiesChange(
    fileId: number,
    currentCopies: number,
    event: ChangeEvent<HTMLInputElement>,
  ) {
    const nextCopies = Number.parseInt(event.target.value, 10);
    if (Number.isNaN(nextCopies)) return;

    const normalizedCopies = Math.max(MIN_COPIES, nextCopies);
    if (normalizedCopies === currentCopies) return;

    queueFileUpdate(fileId, { copies: normalizedCopies });
  }

  function queueFileUpdate(fileId: number, update: FileUpdatePayload) {
    const canQueueUpdate =
      printRequest?.status === "DRAFT" || printRequest?.status === "READY";
    if (!printRequest || !canQueueUpdate || isSavingFilesRef.current) {
      return;
    }

    const requestId = printRequest.id;

    setPrintRequest((current) => {
      if (!current || current.id !== requestId) return current;
      return {
        ...current,
        files: current.files.map((file) =>
          file.id === fileId ? applyLocalFileUpdate(file, update) : file,
        ),
      };
    });
    setError(null);
    setHasUnsavedFileChanges(true);

    const previousUpdate = pendingFileUpdatesRef.current.get(fileId) ?? {};
    pendingFileUpdatesRef.current.set(fileId, { ...previousUpdate, ...update });

    if (updateTimerRef.current !== null) {
      window.clearTimeout(updateTimerRef.current);
    }
    updateTimerRef.current = window.setTimeout(() => {
      updateTimerRef.current = null;
      void flushPendingFileUpdates(requestId);
    }, FILE_UPDATE_DEBOUNCE_MS);
  }

  async function flushPendingFileUpdates(requestId: number) {
    if (isSavingFilesRef.current) return;

    if (pendingFileUpdatesRef.current.size === 0) {
      setHasUnsavedFileChanges(false);
      return;
    }

    isSavingFilesRef.current = true;
    setIsSavingFiles(true);

    try {
      while (pendingFileUpdatesRef.current.size > 0) {
        const nextUpdate = pendingFileUpdatesRef.current.entries().next().value;
        if (!nextUpdate) break;

        const [fileId, update] = nextUpdate;
        pendingFileUpdatesRef.current.delete(fileId);

        const updatedRequest = await updateFilePrintRequest(
          requestId,
          fileId,
          update,
        );

        if (updatedRequest.status === "DRAFT") {
          setQr(null);
        }

        setPrintRequest((current) => {
          if (!current || current.id !== updatedRequest.id) return current;

          const updatedFile = updatedRequest.files.find(
            (file) => file.id === fileId,
          );
          if (!updatedFile) return updatedRequest;

          return {
            ...current,
            status: updatedRequest.status,
            total_cost_centavos: updatedRequest.total_cost_centavos,
            total_file_size_bytes: updatedRequest.total_file_size_bytes,
            files: current.files.map((file) =>
              file.id === fileId ? updatedFile : file,
            ),
          };
        });
      }

      setHasUnsavedFileChanges(false);
    } catch (caughtError) {
      pendingFileUpdatesRef.current.clear();
      setError(
        caughtError instanceof Error
          ? caughtError.message
          : "Could not update file.",
      );

      try {
        const freshRequest = await getPrintRequest(requestId);
        if (freshRequest.status !== "READY") {
          setQr(null);
        }
        setPrintRequest((current) =>
          current && current.id === freshRequest.id ? freshRequest : current,
        );
      } catch {
        // Keep the update error visible if reloading the request also fails.
      }

      setHasUnsavedFileChanges(false);
    } finally {
      isSavingFilesRef.current = false;
      setIsSavingFiles(false);
    }
  }

  function handleCloseDeleteModal() {
    setAreYouSureModalOpen(false);
    setFilePendingDelete(null);
  }

  async function handleFileDelete() {
    if (!printRequest || !filePendingDelete || isDeletingFile) return;

    const requestId = printRequest.id;
    const fileToDelete = filePendingDelete;

    setIsDeletingFile(true);
    setError(null);

    try {
      const updatedRequest = await deleteFilePrintRequest(
        requestId,
        fileToDelete.id,
      );
      setPrintRequest(updatedRequest);
      setQr(null);
    } catch (caughtError) {
      setError(
        caughtError instanceof Error
          ? caughtError.message
          : "Could not delete file.",
      );

      try {
        const freshRequest = await getPrintRequest(requestId);
        if (freshRequest.status !== "READY") {
          setQr(null);
        }
        setPrintRequest((current) =>
          current && current.id === freshRequest.id ? freshRequest : current,
        );
      } catch {
        // Keep the delete error visible if reloading the request also fails.
      }
    } finally {
      setIsDeletingFile(false);
    }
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

  const canEditFiles =
    (printRequest?.status === "DRAFT" || printRequest?.status === "READY") &&
    !isSavingFiles &&
    !isUploading &&
    !isGeneratingQr &&
    !isDeletingFile;

  const canDeleteFiles = canEditFiles && !hasUnsavedFileChanges;

  const canGenerateQr =
    printRequest?.status === "DRAFT" || printRequest?.status === "READY";

  return (
    <main className="mx-auto flex w-full max-w-4xl flex-col gap-4">
      <AreYouSureModal
        open={areYouSureModalOpen}
        onClose={handleCloseDeleteModal}
        onConfirm={() => handleFileDelete()}
        variant="danger"
        title="Delete file?"
        description={
          filePendingDelete
            ? `Remove "${filePendingDelete.original_filename}" from this print request? This cannot be undone.`
            : "Remove this file from the print request?"
        }
        confirmLabel={isDeletingFile ? "Deleting..." : "Delete"}
      />

      <GenericMessageModal
        open={genericMessageModalOpen}
        onClose={() => setGenericMessageModalOpen(false)}
        header=""
        title={genericMessageModalTitle}
        description={genericMessageModalDescription}
      />

      <input
        ref={fileInputRef}
        type="file"
        accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
        className="hidden"
        onChange={handleFileChange}
      />

      <div className="flex flex-col w-full justify-center p-2 gap-2">

      <section className="flex flex-col gap-2 rounded-lg border p-4">
        <h2 className="mb-1 text-base font-semibold">Upload options</h2>

        <div className="flex flex-col sm:flex-row justify-between gap-4">
          <div>
            <p className="mb-2 text-sm font-medium">Color mode</p>
            <div className="flex flex-wrap gap-2">
              {COLOR_OPTIONS.map((option) => (
                <CommonButton
                  key={option.value}
                  type="button"
                  variant={colorMode === option.value ? "default" : "outline"}
                  disabled={isUploading}
                  onClick={() => setColorMode(option.value)}
                >
                  {option.label}
                </CommonButton>
              ))}
            </div>
          </div>

          <div>
            <p className="mb-2 text-sm font-medium">Copies</p>
            <div className="flex items-center gap-2">
              <CommonButton
                  type="button"
                  className="p-2"
                  variant="outline"
                  aria-label="Decrease copies"
                  disabled={isUploading || copies <= MIN_COPIES}
                  onClick={() => setCopies((current) => Math.max(MIN_COPIES, current - 1))}
              >
                <Minus />
              </CommonButton>
              <input
                  type="number"
                  min={MIN_COPIES}
                  step={1}
                  value={copies}
                  disabled={isUploading}
                  aria-label="Number of copies"
                  onChange={handleCopiesChange}
                  className="
                    h-8
                    w-16
                    rounded-lg
                    border
                    border-input
                    bg-background
                    text-center
                    text-sm
                    outline-none
                    focus-visible:border-ring
                    focus-visible:ring-3
                    focus-visible:ring-ring/50
                    disabled:opacity-50
                    no-spinner
                  "
              />
              <CommonButton
                  type="button"
                  className="p-2"
                  variant="outline"
                  aria-label="Increase copies"
                  disabled={isUploading}
                  onClick={() => setCopies((current) => current + 1)}
              >
                <Plus />
              </CommonButton>
            </div>
          </div>
        </div>

        <CommonButton
          type="button"
          disabled={
            isLoadingRequest ||
            isUploading ||
            isGeneratingQr ||
            isSavingFiles ||
            isDeletingFile ||
            hasUnsavedFileChanges
          }
          onClick={() => fileInputRef.current?.click()}
        >
          {isLoadingRequest ? "Loading..." : isUploading ? "Uploading..." : "Upload file"}
        </CommonButton>
      </section>


      {printRequest && (
        <section className="rounded-lg border p-4">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              Request id: {printRequest.id}
            </h2>
            <span className="text-xs font-medium text-muted-foreground">
              {printRequest.status}
            </span>
          </div>

          <p className="mb-4 flex flex-wrap items-center gap-2 text-sm">
            <span>
              Total: <strong>{formatCentavos(printRequest.total_cost_centavos)}</strong>
            </span>
            {(hasUnsavedFileChanges || isSavingFiles) && (
              <span className="text-xs text-muted-foreground">
                  recalculating...
              </span>
            )}
          </p>

          {printRequest.status === "READY" && (
            <p className="mb-4 text-xs text-muted-foreground">
              Editing a file will invalidate the QR code and reopen the request
              as a draft.
            </p>
          )}

          {printRequest.status !== "DRAFT" && printRequest.status !== "READY" && (
            <p className="mb-4 text-xs text-muted-foreground">
              File options cannot be edited while the request is{" "}
              {printRequest.status.toLowerCase()}.
            </p>
          )}

          <ul className="flex flex-col gap-2">
            {printRequest.files.map((file) => (
              <li
                key={file.id}
                className="flex flex-col sm:flex-row gap-3 rounded-md border p-3  justify-between"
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

                <div className="flex shrink-0 flex-col gap-2 sm:items-end">
                  <span className="flex gap-2 text-md font-medium">
                    {formatCentavos(file.subtotal_cost_centavos)}
                    <button
                      type="button"
                      aria-label={`Delete ${file.original_filename}`}
                      disabled={!canDeleteFiles}
                      onClick={() => {
                        setFilePendingDelete(file);
                        setAreYouSureModalOpen(true);
                      }}
                      className="cursor-pointer text-red-500 hover:text-red-300 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:text-red-500"
                    >
                      <Trash size={18} />
                    </button>
                  </span>

                  <div className="flex flex-wrap items-center gap-2">
                    <div className="flex items-center gap-1">
                      <CommonButton
                          type="button"
                          className="p-2"
                          variant="outline"
                          aria-label={`Decrease copies for ${file.original_filename}`}
                          disabled={!canEditFiles || file.copies <= MIN_COPIES}
                          onClick={() =>
                            queueFileUpdate(file.id, { copies: file.copies - 1 })
                          }
                      >
                        <Minus />
                      </CommonButton>
                      <input
                          type="number"
                          min={MIN_COPIES}
                          step={1}
                          value={file.copies}
                          disabled={!canEditFiles}
                          aria-label={`Number of copies for ${file.original_filename}`}
                          onChange={(event) =>
                            handleFileCopiesChange(file.id, file.copies, event)
                          }
                          className="
                          h-8
                          w-14
                          rounded-lg
                          border
                          border-input
                          bg-background
                          text-center
                          text-sm
                          outline-none
                          focus-visible:border-ring
                          focus-visible:ring-3
                          focus-visible:ring-ring/50
                          disabled:opacity-50
                          no-spinner
                          "
                      />
                      <CommonButton
                          type="button"
                          className="p-2"
                          variant="outline"
                          aria-label={`Increase copies for ${file.original_filename}`}
                          disabled={!canEditFiles}
                          onClick={() =>
                            queueFileUpdate(file.id, { copies: file.copies + 1 })
                          }
                      >
                        <Plus />
                      </CommonButton>
                    </div>

                    <div className="flex flex-wrap gap-1">
                      {COLOR_OPTIONS.map((option) => (
                        <Button
                          key={option.value}
                          type="button"
                          size="sm"
                          variant={
                            file.color_mode === option.value ? "default" : "outline"
                          }
                          disabled={!canEditFiles}
                          aria-pressed={file.color_mode === option.value}
                          onClick={() => {
                            if (file.color_mode === option.value) return;
                            queueFileUpdate(file.id, { colorMode: option.value });
                          }}
                        >
                          {option.label}
                        </Button>
                      ))}
                    </div>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
      </div>

      <div className="flex flex-col w-full justify-center border-2 p-2 gap-2">

      {qr && <GenerateQR qr={qr} />}

        <CommonButton
          type="button"
          disabled={
            !canGenerateQr ||
            isLoadingRequest ||
            isUploading ||
            isGeneratingQr ||
            isSavingFiles ||
            isDeletingFile ||
            hasUnsavedFileChanges
          }
          onClick={() => void handleGenerateQr()}
        >
          {isGeneratingQr
            ? "Generating QR..."
            : qr
              ? "Generate new QR"
              : "Generate QR"}
        </CommonButton>
      </div>

      {isLoadingRequest && (
        <p className="text-center text-sm text-muted-foreground">
          Loading active request...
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

      {!isLoadingRequest && !printRequest && (
        <p className="text-center text-sm text-muted-foreground">
          No active print request yet. Upload a file to start one.
        </p>
      )}


    </main>
  );
}
