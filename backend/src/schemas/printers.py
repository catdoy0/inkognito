from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from src.models.enums import PrinterStatus


class PrintRequestClaimRequest(BaseModel):
    qr_token: str = Field(min_length=20, max_length=512)
    device_token: str = Field(min_length=20, max_length=512)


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
    device_token_hash: str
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
    message: str = "Save this token now; it is only returned once."


class PrinterTokenRotateResponse(BaseModel):
    printer_id: int
    device_token: str
    message: str = "Save this token now; the previous token is no longer valid."
