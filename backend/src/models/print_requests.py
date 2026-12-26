from datetime import datetime, timezone

from sqlmodel import Field, SQLModel

from src.models.enums import PrintRequestStatus


class Print_Requests(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)

    status: PrintRequestStatus = Field(default=PrintRequestStatus.DRAFT, index=True)

    total_cost_centavos: int = Field(default=0)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = None

    qr_token_hash: str | None = Field(default=None, max_length=64, unique=True)
    qr_created_at: datetime | None = None
    qr_expires_at: datetime | None = None
    qr_claimed_at: datetime | None = None
    qr_used_at: datetime | None = None
    claimed_by_printer_id: int | None = Field(default=None, foreign_key="printers.id")
