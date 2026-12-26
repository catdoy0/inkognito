from decimal import Decimal

from sqlmodel import Column, Field, Numeric, SQLModel


class Paper_Sizes(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)

    name: str = Field(max_length=50, unique=True)

    price_increase_centavos: int = Field(default=0)

    width_in: Decimal = Field(sa_column=Column(Numeric(5, 2), nullable=False))
    height_in: Decimal = Field(sa_column=Column(Numeric(5, 2), nullable=False))

    is_active: bool = Field(default=True)
