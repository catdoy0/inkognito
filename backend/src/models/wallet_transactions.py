from datetime import datetime, timezone

from sqlmodel import Field, SQLModel

from src.models.enums import TransactionType


class Wallet_Transactions(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)

    user_id: int = Field(foreign_key="users.id", index=True)
    amount_centavos: int
    transaction_type: TransactionType

    payment_id: int | None = Field(default=None, foreign_key="payments.id")
    print_requests_id: int | None = Field(default=None, foreign_key="print_requests.id")
    processed_by: int | None = Field(default=None, foreign_key="users.id")

    description: str | None = Field(default=None, max_length=255)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
