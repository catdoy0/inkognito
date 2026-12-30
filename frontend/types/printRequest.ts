export type ColorMode = "BLACK_AND_WHITE" | "COLOR";
export type FileType = "DOCUMENT" | "IMAGE" | "ID_PHOTO";
export type PrintRequestStatus = "DRAFT" | "READY" | "PRINTING" | "COMPLETED" | "CANCELLED";

export interface FileRecordRead {
  id: number;
  original_filename: string;
  mime_type: string | null;
  file_type: FileType;
  file_size: number | null;
  copies: number;
  page_count: number;
  paper_size_id: number;
  color_mode: ColorMode;
  subtotal_cost_centavos: number;
  created_at: string;
}

export interface PrintRequestRead {
  id: number;
  user_id: number;
  status: PrintRequestStatus;
  total_cost_centavos: number;
  total_file_size_bytes: number;
  created_at: string;
  updated_at?: string | null;
  files: FileRecordRead[];
}

export interface PrintRequestQrRead {
  print_request_id: number;
  status: PrintRequestStatus;
  total_cost_centavos: number;
  qr_token: string;
  qr_created_at: string;
  qr_expires_at: string;
}

export interface PrintRequestClaimWaitRead {
  print_request_id: number;
  status: PrintRequestStatus;
  total_cost_centavos: number;
  claimed: boolean;
  expired: boolean;
  timed_out: boolean;
  qr_claimed_at: string | null;
  qr_used_at: string | null;
  qr_expires_at: string | null;
  claimed_by_printer_id: number | null;
}
