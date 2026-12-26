from datetime import datetime, timezone
from decimal import Decimal

from sqlmodel import Column, Field, Numeric, SQLModel

from src.models.enums import ColorMode


class Print_Prices(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)

    color_mode: ColorMode = Field(index=True)

    min_coverage: Decimal = Field(sa_column=Column(Numeric(5, 2), nullable=False))
    max_coverage: Decimal | None = Field(
        default=None, sa_column=Column(Numeric(5, 2), nullable=True)
    )

    price_per_page_centavos: int

    is_active: bool = Field(default=True)

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = None
