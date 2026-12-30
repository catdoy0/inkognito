import type {
  ColorMode,
  PrintRequestClaimWaitRead,
  PrintRequestQrRead,
  PrintRequestRead,
  PrintRequestStatus,
} from "@/types/printRequest";
import { apiFetch, readApiError } from "./api-fetch";

export interface UploadFilePrintRequestOptions {
  printRequestId?: number;
  paperSizeId?: number;
  colorMode?: ColorMode;
  copies?: number;
}

export interface UpdateFilePrintRequestOptions {
  paperSizeId?: number;
  colorMode?: ColorMode;
  copies?: number;
}

export interface WaitForClaimPrintRequestOptions {
  timeoutSeconds?: number;
  signal?: AbortSignal;
}

export async function listPrintRequests(status: PrintRequestStatus = "DRAFT"): Promise<PrintRequestRead[]> {
  const response = await apiFetch(
    `/print-requests/list_print_requests?status=${status}`,
  );
  if (!response.ok) {
    throw new Error(await readApiError(response, "Could not load print requests."));
  }
  return response.json();
}

export async function getPrintRequest(id: number): Promise<PrintRequestRead> {
  const response = await apiFetch(
    `/print-requests/get_print_request/${id}`,
  );
  if (!response.ok) {
    throw new Error(await readApiError(response, "Could not load print request."));
  }
  return response.json();
}

export async function generateQrPrintRequest(id: number): Promise<PrintRequestQrRead> {
  const response = await apiFetch(`/print-requests/generate_qr/${id}`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(await readApiError(response, "Could not generate QR code."));
  }
  return response.json();
}

export async function uploadFilePrintRequest(
  file: File,
  options: UploadFilePrintRequestOptions = {},
): Promise<PrintRequestRead> {
  const formData = new FormData();
  formData.append("file", file);

  if (options.printRequestId !== undefined) {
    formData.append("print_request_id", String(options.printRequestId));
  }
  if (options.paperSizeId !== undefined) {
    formData.append("paper_size_id", String(options.paperSizeId));
  }
  if (options.colorMode !== undefined) {
    formData.append("color_mode", options.colorMode);
  }
  if (options.copies !== undefined) {
    formData.append("copies", String(options.copies));
  }

  const response = await apiFetch("/print-requests/upload_file", {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    throw new Error(await readApiError(response, "Could not upload file."));
  }
  return response.json();
}

export async function updateFilePrintRequest(
  printRequestId: number,
  fileId: number,
  options: UpdateFilePrintRequestOptions,
): Promise<PrintRequestRead> {
  const body: {
    paper_size_id?: number;
    color_mode?: ColorMode;
    copies?: number;
  } = {};

  if (options.paperSizeId !== undefined) {
    body.paper_size_id = options.paperSizeId;
  }
  if (options.colorMode !== undefined) {
    body.color_mode = options.colorMode;
  }
  if (options.copies !== undefined) {
    body.copies = options.copies;
  }

  const response = await apiFetch(
    `/print-requests/update_print_request_file/${printRequestId}/${fileId}`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
  );
  if (!response.ok) {
    throw new Error(await readApiError(response, "Could not update file."));
  }
  return response.json();
}

export async function deleteFilePrintRequest(
  printRequestId: number,
  fileId: number,
): Promise<PrintRequestRead> {
  const response = await apiFetch(
    `/print-requests/delete_print_request_file/${printRequestId}/${fileId}`,
    {
      method: "DELETE",
    },
  );
  if (!response.ok) {
    throw new Error(await readApiError(response, "Could not delete file."));
  }
  return response.json();
}

export async function waitForClaimPrintRequest(
  id: number,
  options: WaitForClaimPrintRequestOptions = {},
): Promise<PrintRequestClaimWaitRead> {
  const params = new URLSearchParams();
  if (options.timeoutSeconds !== undefined) {
    params.set("timeout_seconds", String(options.timeoutSeconds));
  }

  const query = params.toString();
  const path = query
    ? `/print-requests/wait_for_claim/${id}?${query}`
    : `/print-requests/wait_for_claim/${id}`;
  const response = await apiFetch(path, { signal: options.signal });
  if (!response.ok) {
    throw new Error(
      await readApiError(response, "Could not wait for QR scan."),
    );
  }
  return response.json();
}
