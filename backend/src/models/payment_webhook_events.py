from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class Payment_Webhook_Events(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)

    provider_event_id: str = Field(max_length=255, unique=True)
    payment_id: int | None = Field(default=None, foreign_key="payments.id")
    event_type: str = Field(max_length=100)

    processed_at: datetime | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
