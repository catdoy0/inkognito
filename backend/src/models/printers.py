from datetime import datetime, timezone

from sqlmodel import Field, SQLModel

from src.models.enums import PrinterStatus


class Printers(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)

    name: str = Field(max_length=100)

    device_token: str | None = Field(default=None, max_length=255)
    device_token_hash: str = Field(max_length=255, unique=True)
    cups_printer_name: str = Field(max_length=127)

    manufacturer: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=100)

    status: PrinterStatus = Field(default=PrinterStatus.OFFLINE)
    status_message: str | None = Field(default=None, max_length=255)

    is_active: bool = Field(default=True)

    last_status_at: datetime | None = None

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = None
