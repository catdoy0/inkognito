from datetime import datetime, timezone

from sqlalchemy import Text
from sqlmodel import Field, SQLModel

from src.models.enums import PrintJobStatus


class Print_Jobs(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    print_request_id: int = Field(foreign_key="print_requests.id", index=True)
    printer_id: int | None = Field(default=None, foreign_key="printers.id")
    status: PrintJobStatus = Field(default=PrintJobStatus.QUEUED)
    cups_job_id: str | None = Field(default=None, max_length=100)

    message: str | None = Field(default=None, sa_type=Text)

    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = None
