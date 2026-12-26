from decimal import Decimal

from pydantic import BaseModel


class PaperSizeRead(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    price_increase_centavos: int
    width_in: Decimal
    height_in: Decimal
    is_active: bool
