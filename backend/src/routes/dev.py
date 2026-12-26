from fastapi import APIRouter, HTTPException, Query, status

from src.config import IS_DEVELOPMENT
from src.models.enums import ColorMode
from src.schemas.dev import (
    CreditAdjustmentRequest,
    CreditAdjustmentResponse,
    DevSeedResponse,
    DevUserRead,
    PaperSizeCreate,
    PaperSizeRead,
    PaperSizeUpdate,
    PrintPriceCreate,
    PrintPriceRead,
    PrintPriceUpdate,
)
from src.sql import dev as dev_sql
from src.sql.dev import (
    DevConflictError,
    DevValidationError,
    InsufficientCreditsError,
)

router = APIRouter(tags=["dev"])


def _ensure_development_mode() -> None:
    if not IS_DEVELOPMENT:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")


@router.get("/paper-sizes", response_model=list[PaperSizeRead])
def list_paper_sizes() -> list:
    _ensure_development_mode()
    return dev_sql.list_paper_sizes()


@router.post(
    "/paper-sizes",
    response_model=PaperSizeRead,
    status_code=status.HTTP_201_CREATED,
)
def create_paper_size(data: PaperSizeCreate):
    _ensure_development_mode()
    try:
        return dev_sql.create_paper_size(data)
    except DevConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.patch("/paper-sizes/{paper_size_id}", response_model=PaperSizeRead)
def update_paper_size(paper_size_id: int, data: PaperSizeUpdate):
    _ensure_development_mode()
    try:
        row = dev_sql.update_paper_size(
            paper_size_id,
            data.model_dump(exclude_unset=True),
        )
    except DevConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except DevValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper size not found",
        )
    return row


@router.get("/print-prices", response_model=list[PrintPriceRead])
def list_print_prices(
    color_mode: ColorMode | None = Query(default=None),
) -> list:
    _ensure_development_mode()
    return dev_sql.list_print_prices(color_mode)


@router.post(
    "/print-prices",
    response_model=PrintPriceRead,
    status_code=status.HTTP_201_CREATED,
)
def create_print_price(data: PrintPriceCreate):
    _ensure_development_mode()
    try:
        return dev_sql.create_print_price(data)
    except DevConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except DevValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.patch("/print-prices/{price_id}", response_model=PrintPriceRead)
def update_print_price(price_id: int, data: PrintPriceUpdate):
    _ensure_development_mode()
    try:
        row = dev_sql.update_print_price(
            price_id,
            data.model_dump(exclude_unset=True),
        )
    except DevConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except DevValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Print price not found",
        )
    return row


@router.delete("/print-prices/{price_id}")
def delete_print_price(price_id: int) -> dict[str, str]:
    _ensure_development_mode()
    if not dev_sql.delete_print_price(price_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Print price not found",
        )
    return {"message": "Print price deleted"}


@router.get("/users", response_model=list[DevUserRead])
def list_users() -> list:
    _ensure_development_mode()
    return dev_sql.list_users()


@router.post(
    "/users/{user_id}/credits",
    response_model=CreditAdjustmentResponse,
)
def adjust_user_credits(
    user_id: int,
    data: CreditAdjustmentRequest,
):
    _ensure_development_mode()
    try:
        result = dev_sql.adjust_user_credits(
            user_id,
            data.amount_centavos,
            data.description,
        )
    except InsufficientCreditsError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user, transaction = result
    return CreditAdjustmentResponse(
        user_id=user.id or user_id,
        credits_centavos=user.credits_centavos,
        amount_centavos=transaction.amount_centavos,
        transaction_id=transaction.id or 0,
        description=transaction.description,
    )


@router.post("/seed", response_model=DevSeedResponse)
def seed_defaults() -> DevSeedResponse:
    _ensure_development_mode()
    papers_created, prices_created = dev_sql.seed_dev_defaults()
    return DevSeedResponse(
        paper_sizes_created=papers_created,
        print_prices_created=prices_created,
    )
