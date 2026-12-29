from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from src.models.enums import PrinterStatus, PrintJobStatus, PrintRequestStatus


class PrintRequestClaimRequest(BaseModel):
    qr_token: str = Field(min_length=20, max_length=512)
    device_token: str = Field(min_length=20, max_length=512)


class PrinterStatusUpdateRequest(BaseModel):
    device_token: str = Field(min_length=20, max_length=512)
    status: Literal["ONLINE", "OFFLINE"]


class PrintResultRequest(BaseModel):
    device_token: str = Field(min_length=20, max_length=512)
    print_request_id: int = Field(gt=0)
    status: Literal["COMPLETED", "FAILED"]
    cups_job_id: str | None = Field(default=None, max_length=100)
    message: str | None = Field(default=None, max_length=2000)


class PrintResultResponse(BaseModel):
    print_request_id: int
    printer_id: int
    print_request_status: PrintRequestStatus
    job_status: PrintJobStatus
    cups_job_id: str | None
    message: str | None


class PrinterCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    cups_printer_name: str = Field(min_length=1, max_length=127)
    manufacturer: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=100)

    @field_validator("name", "cups_printer_name")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("value must not be blank")
        return cleaned


class PrinterUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    cups_printer_name: str | None = Field(default=None, min_length=1, max_length=127)
    manufacturer: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None

    @field_validator("name", "cups_printer_name")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("value must not be blank")
        return cleaned


class PrinterRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    cups_printer_name: str
    manufacturer: str | None
    model: str | None
    status: PrinterStatus
    status_message: str | None
    is_active: bool
    last_status_at: datetime | None
    created_at: datetime
    updated_at: datetime | None


class PrinterProvisionResponse(BaseModel):
    printer_id: int
    name: str
    cups_printer_name: str
    device_token: str
    message: str = "Save this token for the kiosk; it will not be shown again."


class PrinterTokenRotateResponse(BaseModel):
    printer_id: int
    device_token: str
    message: str = "Save this token now; the previous token is no longer valid."
