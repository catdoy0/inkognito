import logging
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlmodel import Session, select

from src.database import get_session
from src.models.enums import ColorMode, FileStatus, PrintRequestStatus
from src.models.file_records import File_Records
from src.models.paper_sizes import Paper_Sizes
from src.models.print_prices import Print_Prices
from src.models.print_requests import Print_Requests
from src.models.users import Users
from src.modules import storage
from src.modules.auth.dependencies import require_registered_user
from src.modules.pricing import (
    FilePricing,
    InvalidFileError,
    MissingPriceBandError,
    PageLimitExceededError,
    PricingConfigurationError,
    PricingValidationError,
    UnsupportedFileError,
    price_file_bytes,
)
from src.schemas.print_requests import (
    FileRecordRead,
    FileRecordUpdate,
    PrintRequestRead,
)
from src.sql import print_requests as print_request_sql

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/print-requests", tags=["print requests"])


def _get_owned_request_or_404(
    session: Session,
    request_id: int,
    user_id: int,
) -> Print_Requests:
    print_request = print_request_sql.get_request_for_user(
        session,
        request_id,
        user_id,
    )
    if print_request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Print request not found",
        )
    return print_request


def _ensure_draft(print_request: Print_Requests) -> None:
    if print_request.status != PrintRequestStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only draft print requests can be modified",
        )


def _get_paper_size_or_404(
    session: Session,
    paper_size_id: int | None,
) -> Paper_Sizes:
    if paper_size_id is None:
        paper_size = session.exec(
            select(Paper_Sizes)
            .where(Paper_Sizes.is_active == True)  # noqa: E712
            .order_by(Paper_Sizes.id)  # type: ignore[arg-type]
        ).first()
        if paper_size is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="No active paper size is configured",
            )
        return paper_size

    paper_size = session.get(Paper_Sizes, paper_size_id)
    if paper_size is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper size not found",
        )
    if not paper_size.is_active:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Paper size is not active",
        )
    return paper_size


def _load_price_bands(session: Session, color_mode: ColorMode) -> list[Print_Prices]:
    return list(
        session.exec(
            select(Print_Prices).where(
                Print_Prices.color_mode == color_mode,
                Print_Prices.is_active == True,  # noqa: E712
            )
        ).all()
    )


def _price_file_or_http(
    data: bytes,
    color_mode: ColorMode,
    copies: int,
    paper_size: Paper_Sizes,
    price_bands: list[Print_Prices],
) -> FilePricing:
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
    return pricing


def _inspect_upload_or_http(data: bytes) -> storage.FileMetadata:
    try:
        return storage.inspect_file_bytes(data)
    except (UnsupportedFileError, InvalidFileError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


def _read_stored_file_or_http(file_record: File_Records) -> bytes:
    if not file_record.file_path:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Stored file path is missing",
        )
    try:
        return storage.read_file(file_record.file_path)
    except storage.StorageError as exc:
        logger.warning("Could not read stored file for record %s", file_record.id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Stored file is unavailable",
        ) from exc


def _serialize_request(session: Session, print_request: Print_Requests) -> PrintRequestRead:
    request_id = print_request.id
    files = (
        print_request_sql.list_active_files(session, request_id)
        if request_id is not None
        else []
    )
    return PrintRequestRead(
        id=request_id or 0,
        user_id=print_request.user_id,
        status=print_request.status,
        total_cost_centavos=print_request.total_cost_centavos,
        created_at=print_request.created_at,
        updated_at=print_request.updated_at,
        files=[FileRecordRead.model_validate(file_record) for file_record in files],
    )


def _prepare_upload(
    session: Session,
    data: bytes,
    color_mode: ColorMode,
    copies: int,
    paper_size_id: int | None,
) -> tuple[Paper_Sizes, FilePricing, storage.FileMetadata]:
    paper_size = _get_paper_size_or_404(session, paper_size_id)
    price_bands = _load_price_bands(session, color_mode)
    pricing = _price_file_or_http(
        data,
        color_mode,
        copies,
        paper_size,
        price_bands,
    )
    metadata = _inspect_upload_or_http(data)
    return paper_size, pricing, metadata


def _persist_upload(
    session: Session,
    print_request: Print_Requests,
    *,
    data: bytes,
    filename: str | None,
    paper_size: Paper_Sizes,
    color_mode: ColorMode,
    copies: int,
    pricing: FilePricing,
    metadata: storage.FileMetadata,
) -> PrintRequestRead:
    stored_path: str | None = None
    try:
        if print_request.id is None:
            session.add(print_request)
            session.flush()
        request_id = print_request.id
        if request_id is None:
            raise RuntimeError("Print request ID was not generated")

        stored_path = storage.save_file(request_id, data, metadata)
        file_record = File_Records(
            print_requests_id=request_id,
            original_filename=storage.normalize_original_filename(filename),
            file_path=stored_path,
            mime_type=metadata.mime_type,
            file_type=metadata.file_type,
            file_size=len(data),
            copies=copies,
            page_count=pricing.page_count,
            paper_size_id=paper_size.id or 0,
            color_mode=color_mode,
            subtotal_cost_centavos=pricing.subtotal_cost_centavos,
            status=FileStatus.AVAILABLE,
        )
        session.add(file_record)
        session.flush()
        print_request_sql.recalculate_request_total(session, print_request)
        session.commit()
    except storage.StorageError as exc:
        session.rollback()
        if stored_path is not None:
            try:
                storage.delete_file(stored_path)
            except storage.StorageError:
                logger.warning("Could not clean up stored upload %s", stored_path)
        logger.exception("Could not save upload for print request %s", print_request.id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save uploaded file",
        ) from exc
    except Exception:
        session.rollback()
        if stored_path is not None:
            try:
                storage.delete_file(stored_path)
            except storage.StorageError:
                logger.warning("Could not clean up stored upload %s", stored_path)
        raise

    session.refresh(file_record)
    session.refresh(print_request)
    return _serialize_request(session, print_request)


@router.get("/list_print_requests", response_model=list[PrintRequestRead])
def list_print_requests(
    request_status: PrintRequestStatus | None = Query(default=None, alias="status"),
    user: Users = Depends(require_registered_user),
    session: Session = Depends(get_session),
) -> list[PrintRequestRead]:
    requests = print_request_sql.list_requests_for_user(
        session,
        user.id or 0,
        request_status,
    )
    return [_serialize_request(session, print_request) for print_request in requests]


@router.get("/get_print_request/{print_request_id}", response_model=PrintRequestRead)
def get_print_request(
    print_request_id: int,
    user: Users = Depends(require_registered_user),
    session: Session = Depends(get_session),
) -> PrintRequestRead:
    print_request = _get_owned_request_or_404(session, print_request_id, user.id or 0)
    return _serialize_request(session, print_request)


@router.post(
    "/upload_file",
    response_model=PrintRequestRead,
    status_code=status.HTTP_201_CREATED,
)
def upload_file(
    file: UploadFile = File(...),
    print_request_id: int | None = Form(default=None),
    paper_size_id: int | None = Form(default=None),
    color_mode: ColorMode = Form(default=ColorMode.COLOR),
    copies: int = Form(default=1, ge=1),
    user: Users = Depends(require_registered_user),
    session: Session = Depends(get_session),
) -> PrintRequestRead:
    """
    Verify, price, and store a file immediately.

    Creates a new DRAFT cart when `print_request_id` is omitted; otherwise appends
    the file to the caller's existing draft cart. `paper_size_id` defaults to the
    first active paper size.
    """
    if print_request_id is not None:
        print_request = _get_owned_request_or_404(
            session,
            print_request_id,
            user.id or 0,
        )
        _ensure_draft(print_request)
    else:
        print_request = Print_Requests(
            user_id=user.id or 0,
            status=PrintRequestStatus.DRAFT,
            total_cost_centavos=0,
        )

    data = file.file.read()
    paper_size, pricing, metadata = _prepare_upload(
        session,
        data,
        color_mode,
        copies,
        paper_size_id,
    )
    return _persist_upload(
        session,
        print_request,
        data=data,
        filename=file.filename,
        paper_size=paper_size,
        color_mode=color_mode,
        copies=copies,
        pricing=pricing,
        metadata=metadata,
    )


@router.patch(
    "/update_print_request_file/{print_request_id}/{file_id}",
    response_model=PrintRequestRead,
)
def update_print_request_file(
    print_request_id: int,
    file_id: int,
    data: FileRecordUpdate,
    user: Users = Depends(require_registered_user),
    session: Session = Depends(get_session),
) -> PrintRequestRead:
    """Update a cart file's options and reprice it from the stored upload."""
    print_request = _get_owned_request_or_404(
        session,
        print_request_id,
        user.id or 0,
    )
    _ensure_draft(print_request)

    file_record = print_request_sql.get_active_file(
        session,
        print_request_id,
        file_id,
    )
    if file_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File record not found",
        )

    fields = data.model_dump(exclude_unset=True)
    for key, value in fields.items():
        if value is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{key} must not be null",
            )

    if not fields:
        return _serialize_request(session, print_request)

    new_copies = int(fields.get("copies", file_record.copies))
    new_color_mode = fields.get("color_mode", file_record.color_mode)
    new_paper_size_id = int(fields.get("paper_size_id", file_record.paper_size_id))

    paper_size = _get_paper_size_or_404(session, new_paper_size_id)
    price_bands = _load_price_bands(session, new_color_mode)
    stored_bytes = _read_stored_file_or_http(file_record)
    pricing = _price_file_or_http(
        stored_bytes,
        new_color_mode,
        new_copies,
        paper_size,
        price_bands,
    )

    file_record.copies = new_copies
    file_record.color_mode = new_color_mode
    file_record.paper_size_id = paper_size.id or new_paper_size_id
    file_record.page_count = pricing.page_count
    file_record.subtotal_cost_centavos = pricing.subtotal_cost_centavos
    session.add(file_record)
    print_request_sql.recalculate_request_total(session, print_request)
    session.commit()
    session.refresh(file_record)
    session.refresh(print_request)
    return _serialize_request(session, print_request)


@router.delete(
    "/delete_print_request_file/{print_request_id}/{file_id}",
    response_model=PrintRequestRead,
)
def delete_print_request_file(
    print_request_id: int,
    file_id: int,
    user: Users = Depends(require_registered_user),
    session: Session = Depends(get_session),
) -> PrintRequestRead:
    """Soft-delete a cart file, update the cart total, and remove its stored bytes."""
    print_request = _get_owned_request_or_404(
        session,
        print_request_id,
        user.id or 0,
    )
    _ensure_draft(print_request)

    file_record = print_request_sql.get_active_file(
        session,
        print_request_id,
        file_id,
    )
    if file_record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File record not found",
        )

    file_record.status = FileStatus.DELETED
    file_record.deleted_at = datetime.now(timezone.utc)
    session.add(file_record)
    print_request_sql.recalculate_request_total(session, print_request)
    session.commit()
    session.refresh(file_record)
    session.refresh(print_request)

    if file_record.file_path:
        try:
            storage.delete_file(file_record.file_path)
        except storage.StorageError:
            logger.warning("Could not remove stored upload %s", file_record.file_path)

    return _serialize_request(session, print_request)
