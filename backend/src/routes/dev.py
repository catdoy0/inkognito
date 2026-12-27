from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status
from sqlmodel import Session, select

from src.config import IS_DEVELOPMENT, MAX_FILE_SIZE_BYTES
from src.database import engine
from src.models.enums import ColorMode
from src.models.paper_sizes import Paper_Sizes
from src.models.print_prices import Print_Prices
from src.modules.pricing import (
    InvalidFileError,
    MissingPriceBandError,
    PageLimitExceededError,
    PricingConfigurationError,
    PricingValidationError,
    UnsupportedFileError,
    price_file_bytes,
)
from src.schemas.dev import (
    CreditAdjustmentRequest,
    CreditAdjustmentResponse,
    DevPasswordChangeRequest,
    DevPasswordChangeResponse,
    DevSeedResponse,
    DevUserRead,
    PaperSizeCreate,
    PaperSizeRead,
    PaperSizeUpdate,
    PricingPreviewPage,
    PricingPreviewResponse,
    PrintPriceCreate,
    PrintPriceRead,
    PrintPriceUpdate,
)
from src.schemas.printers import (
    PrinterCreateRequest,
    PrinterProvisionResponse,
    PrinterRead,
    PrinterTokenRotateResponse,
    PrinterUpdateRequest,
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


@router.post(
    "/create_printer",
    response_model=PrinterProvisionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_printer(data: PrinterCreateRequest) -> PrinterProvisionResponse:
    """Development-only provisioning; returns the raw device token."""
    _ensure_development_mode()
    printer, device_token = dev_sql.create_printer(data)
    return PrinterProvisionResponse(
        printer_id=printer.id or 0,
        name=printer.name,
        cups_printer_name=printer.cups_printer_name,
        device_token=device_token,
    )


@router.get("/list_printers", response_model=list[PrinterRead])
def list_printers() -> list:
    _ensure_development_mode()
    return dev_sql.list_printers()


@router.get("/get_printer/{printer_id}", response_model=PrinterRead)
def get_printer(printer_id: int) -> PrinterRead:
    _ensure_development_mode()
    printer = dev_sql.get_printer(printer_id)
    if printer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Printer not found",
        )
    return printer # type: ignore


@router.patch("/update_printer/{printer_id}", response_model=PrinterRead)
def update_printer(printer_id: int, data: PrinterUpdateRequest) -> PrinterRead:
    _ensure_development_mode()
    try:
        printer = dev_sql.update_printer(
            printer_id,
            data.model_dump(exclude_unset=True),
        )
    except DevValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    if printer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Printer not found",
        )
    return printer # type: ignore


@router.delete("/delete_printer/{printer_id}")
def delete_printer(printer_id: int) -> dict[str, str]:
    _ensure_development_mode()
    if not dev_sql.deactivate_printer(printer_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Printer not found",
        )
    return {"message": "Printer deactivated"}


@router.post(
    "/rotate_printer_device_token/{printer_id}",
    response_model=PrinterTokenRotateResponse,
)
def rotate_printer_device_token(printer_id: int) -> PrinterTokenRotateResponse:
    _ensure_development_mode()
    result = dev_sql.rotate_printer_device_token(printer_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Printer not found",
        )
    printer, device_token = result
    return PrinterTokenRotateResponse(
        printer_id=printer.id or printer_id,
        device_token=device_token,
    )


@router.get("/list_paper_sizes", response_model=list[PaperSizeRead])
def list_paper_sizes() -> list:
    _ensure_development_mode()
    return dev_sql.list_paper_sizes()


@router.post(
    "/create_paper_size",
    response_model=PaperSizeRead,
    status_code=status.HTTP_201_CREATED,
)
def create_paper_size(data: PaperSizeCreate):
    _ensure_development_mode()
    try:
        return dev_sql.create_paper_size(data)
    except DevConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.patch("/update_paper_size/{paper_size_id}", response_model=PaperSizeRead)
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


@router.get("/list_print_prices", response_model=list[PrintPriceRead])
def list_print_prices(
    color_mode: ColorMode | None = Query(default=None),
) -> list:
    _ensure_development_mode()
    return dev_sql.list_print_prices(color_mode)


@router.post(
    "/create_print_price",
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


@router.patch("/update_print_price/{price_id}", response_model=PrintPriceRead)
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


@router.delete("/delete_print_price/{price_id}")
def delete_print_price(price_id: int) -> dict[str, str]:
    _ensure_development_mode()
    if not dev_sql.delete_print_price(price_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Print price not found",
        )
    return {"message": "Print price deleted"}


@router.get("/list_users", response_model=list[DevUserRead])
def list_users() -> list:
    _ensure_development_mode()
    return dev_sql.list_users()


@router.post(
    "/change_user_password/{user_id}",
    response_model=DevPasswordChangeResponse,
)
def change_user_password(
    user_id: int,
    data: DevPasswordChangeRequest,
) -> DevPasswordChangeResponse:
    """Dev-only: set a password for a user, including Google OAuth accounts."""
    _ensure_development_mode()
    user = dev_sql.set_user_password(user_id, data.new_password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return DevPasswordChangeResponse(
        user_id=user.id or user_id,
        email=user.email,
    )


@router.post(
    "/adjust_user_credits/{user_id}",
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


@router.post("/seed_defaults", response_model=DevSeedResponse)
def seed_defaults() -> DevSeedResponse:
    _ensure_development_mode()
    papers_created, prices_created = dev_sql.seed_dev_defaults()
    return DevSeedResponse(
        paper_sizes_created=papers_created,
        print_prices_created=prices_created,
    )


@router.post("/preview_pricing", response_model=PricingPreviewResponse)
def preview_pricing(
    file: UploadFile = File(...),
    color_mode: ColorMode = Form(default=ColorMode.COLOR),
    paper_size_id: int | None = Form(default=None),
    copies: int = Form(default=1),
) -> PricingPreviewResponse:
    """Dev-only: analyze an uploaded file and show per-page pricing."""
    _ensure_development_mode()

    data = file.file.read()
    if len(data) > MAX_FILE_SIZE_BYTES:
        limit_mib = MAX_FILE_SIZE_BYTES / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File size limit is {limit_mib:g} MiB.",
        )
    with Session(engine) as session:
        if paper_size_id is None:
            paper_size = session.exec(
                select(Paper_Sizes)
                .where(Paper_Sizes.is_active == True)  # noqa: E712
                .order_by(Paper_Sizes.id) # type: ignore
            ).first()
        else:
            paper_size = session.get(Paper_Sizes, paper_size_id)

        if paper_size is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Paper size not found",
            )

        price_bands = session.exec(
            select(Print_Prices).where(
                Print_Prices.color_mode == color_mode,
                Print_Prices.is_active == True,  # noqa: E712
            )
        ).all()

    try:
        pricing = price_file_bytes(
            data,
            color_mode,
            copies,
            paper_size,
            price_bands,
        )
    except PageLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(exc),
        ) from exc
    except (UnsupportedFileError, InvalidFileError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except (
        MissingPriceBandError,
        PricingConfigurationError,
        PricingValidationError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    return PricingPreviewResponse(
        filename=file.filename,
        color_mode=color_mode,
        paper_size_id=paper_size.id or 0,
        copies=copies,
        page_count=pricing.page_count,
        subtotal_cost_centavos=pricing.subtotal_cost_centavos,
        pages=[
            PricingPreviewPage(
                page_number=page.page_number,
                coverage_percent=page.coverage_percent,
                price_band_id=page.price_band_id,
                base_price_per_page_centavos=page.base_price_per_page_centavos,
                paper_increase_centavos=page.paper_increase_centavos,
                page_price_centavos=page.page_price_centavos,
            )
            for page in pricing.pages
        ],
    )
