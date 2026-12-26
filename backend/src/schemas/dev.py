from datetime import datetime
from decimal import Decimal
from typing import Self

from pydantic import BaseModel, Field, field_validator, model_validator

from src.models.enums import ColorMode, UserRole
from src.schemas.paper_sizes import PaperSizeRead


class PaperSizeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    price_increase_centavos: int = Field(default=0, ge=0)
    width_in: Decimal = Field(gt=0, le=999.99)
    height_in: Decimal = Field(gt=0, le=999.99)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned


class PaperSizeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    price_increase_centavos: int | None = Field(default=None, ge=0)
    width_in: Decimal | None = Field(default=None, gt=0, le=999.99)
    height_in: Decimal | None = Field(default=None, gt=0, le=999.99)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name must not be blank")
        return cleaned


class PrintPriceCreate(BaseModel):
    color_mode: ColorMode
    min_coverage: Decimal = Field(ge=0, le=100)
    max_coverage: Decimal | None = Field(default=None, ge=0, le=100)
    price_per_page_centavos: int = Field(ge=0)
    is_active: bool = True

    @model_validator(mode="after")
    def validate_band(self) -> Self:
        if self.max_coverage is not None and self.max_coverage <= self.min_coverage:
            raise ValueError("max_coverage must be greater than min_coverage")
        return self


class PrintPriceUpdate(BaseModel):
    color_mode: ColorMode | None = None
    min_coverage: Decimal | None = Field(default=None, ge=0, le=100)
    max_coverage: Decimal | None = Field(default=None, ge=0, le=100)
    price_per_page_centavos: int | None = Field(default=None, ge=0)
    is_active: bool | None = None


class PrintPriceRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    color_mode: ColorMode
    min_coverage: Decimal
    max_coverage: Decimal | None
    price_per_page_centavos: int
    is_active: bool
    created_at: datetime
    updated_at: datetime | None


class DevUserRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    email: str
    first_name: str | None = None
    last_name: str | None = None
    role: UserRole
    is_active: bool
    credits_centavos: int


class CreditAdjustmentRequest(BaseModel):
    amount_centavos: int
    description: str | None = Field(default=None, max_length=255)

    @field_validator("amount_centavos")
    @classmethod
    def amount_not_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("amount_centavos must not be zero")
        return value


class CreditAdjustmentResponse(BaseModel):
    user_id: int
    credits_centavos: int
    amount_centavos: int
    transaction_id: int
    description: str | None = None


class DevPasswordChangeRequest(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def password_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("new_password must not be blank")
        return value


class DevPasswordChangeResponse(BaseModel):
    user_id: int
    email: str
    message: str = "Password updated"


class DevSeedResponse(BaseModel):
    paper_sizes_created: int
    print_prices_created: int


class PricingPreviewPage(BaseModel):
    page_number: int
    coverage_percent: Decimal
    price_band_id: int | None
    base_price_per_page_centavos: int
    paper_increase_centavos: int
    page_price_centavos: int


class PricingPreviewResponse(BaseModel):
    filename: str | None
    color_mode: ColorMode
    paper_size_id: int
    copies: int
    page_count: int
    subtotal_cost_centavos: int
    pages: list[PricingPreviewPage]
