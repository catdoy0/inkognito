from datetime import datetime

from pydantic import BaseModel, Field

from src.models.enums import ColorMode, FileType, PrintRequestStatus


class FileRecordRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    original_filename: str
    mime_type: str | None = None
    file_type: FileType
    file_size: int | None = None
    copies: int
    page_count: int
    paper_size_id: int
    color_mode: ColorMode
    subtotal_cost_centavos: int
    created_at: datetime


class PrintRequestRead(BaseModel):
    id: int
    user_id: int
    status: PrintRequestStatus
    total_cost_centavos: int
    total_file_size_bytes: int
    created_at: datetime
    updated_at: datetime | None = None
    files: list[FileRecordRead] = Field(default_factory=list)


class FileRecordUpdate(BaseModel):
    copies: int | None = Field(default=None, ge=1)
    color_mode: ColorMode | None = None
    paper_size_id: int | None = Field(default=None, gt=0)


class PrintRequestQrRead(BaseModel):
    print_request_id: int
    status: PrintRequestStatus
    total_cost_centavos: int
    qr_token: str
    qr_created_at: datetime
    qr_expires_at: datetime


class PrintRequestClaimWaitRead(BaseModel):
    print_request_id: int
    status: PrintRequestStatus
    total_cost_centavos: int
    claimed: bool
    expired: bool
    timed_out: bool
    qr_claimed_at: datetime | None = None
    qr_used_at: datetime | None = None
    qr_expires_at: datetime | None = None
    claimed_by_printer_id: int | None = None
