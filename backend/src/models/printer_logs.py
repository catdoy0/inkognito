from datetime import datetime, timezone

from sqlalchemy import Text
from sqlmodel import Field, SQLModel

from src.models.enums import PrinterLogLevel


class Printer_Logs(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    printer_id: int = Field(foreign_key="printers.id", index=True)
    print_job_id: int | None = Field(default=None, foreign_key="print_jobs.id")
    cups_job_id: str | None = Field(default=None, max_length=100)
    level: PrinterLogLevel
    event_type: str = Field(max_length=100)
    message: str = Field(sa_type=Text)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
