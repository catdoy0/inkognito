import filecmp
import logging
import tempfile
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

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
from sqlalchemy import update
from sqlmodel import Session, select

from src.config import MAX_FILE_SIZE_BYTES, MAX_PRINT_REQUEST_SIZE_BYTES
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
from src.modules.qr import generate_qr_token, hash_qr_token, is_qr_expired
from src.schemas.print_requests import (
    FileRecordRead,
    FileRecordUpdate,
    PrintRequestClaimWaitRead,
    PrintRequestQrRead,
    PrintRequestRead,
)
from src.sql import print_requests as print_request_sql

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/print-requests", tags=["print requests"])

# Content-based duplicate check within the user's current draft cart.
# Set to False if scanning many stored files becomes a bottleneck.
CHECK_FOR_DUPLICATE_FILES = True

QR_CODE_TTL_SECONDS = 5 * 60
LONG_POLL_TIMEOUT_SECONDS = 25
LONG_POLL_MAX_TIMEOUT_SECONDS = 60
LONG_POLL_POLL_INTERVAL_SECONDS = 0.25


def _get_owned_request_or_404(
    session: Session,
    request_id: int,
    user_id: int,
    *,
    for_update: bool = False,
) -> Print_Requests:
    print_request = print_request_sql.get_request_for_user(
        session,
        request_id,
        user_id,
        for_update=for_update,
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


def _is_unused_ready_with_qr(print_request: Print_Requests) -> bool:
    return (
        print_request.status == PrintRequestStatus.READY
        and print_request.qr_token_hash is not None
        and print_request.qr_expires_at is not None
        and print_request.qr_claimed_at is None
        and print_request.qr_used_at is None
    )


def _reopen_ready_request_as_draft(print_request: Print_Requests) -> None:
    print_request.status = PrintRequestStatus.DRAFT
    print_request.qr_token_hash = None
    print_request.qr_created_at = None
    print_request.qr_expires_at = None
    print_request.qr_claimed_at = None
    print_request.qr_used_at = None
    print_request.claimed_by_printer_id = None


def _reopen_expired_unused_ready_if_needed(
    session: Session,
    print_request: Print_Requests,
    *,
    commit: bool = True,
) -> bool:
    """Lazily return an expired, unclaimed READY request to an editable DRAFT."""
    if not _is_unused_ready_with_qr(print_request):
        return False
    now = datetime.now(UTC)
    if not is_qr_expired(print_request.qr_expires_at, now):
        return False
    request_id = print_request.id
    if request_id is None:
        return False

    result = session.exec(
        update(Print_Requests)
        .where(
            Print_Requests.id == request_id,  # type: ignore[arg-type]
            Print_Requests.status == PrintRequestStatus.READY,  # type: ignore[arg-type]
            Print_Requests.qr_token_hash.is_not(None),  # type: ignore[union-attr]
            Print_Requests.qr_expires_at.is_not(None),  # type: ignore[union-attr]
            Print_Requests.qr_expires_at <= now,  # type: ignore[operator]
            Print_Requests.qr_claimed_at.is_(None),  # type: ignore[union-attr]
            Print_Requests.qr_used_at.is_(None),  # type: ignore[union-attr]
        )
        .values(
            status=PrintRequestStatus.DRAFT,
            qr_token_hash=None,
            qr_created_at=None,
            qr_expires_at=None,
            qr_claimed_at=None,
            qr_used_at=None,
            claimed_by_printer_id=None,
            updated_at=now,
        )
    )
    if result.rowcount != 1:
        # Another request changed the row (for example a concurrent claim)
        # while this request was checking expiry; use the latest state.
        session.refresh(print_request)
        return False

    if commit:
        session.commit()
    session.refresh(print_request)
    return True


def _ensure_upload_target(print_request: Print_Requests) -> None:
    if print_request.status == PrintRequestStatus.DRAFT:
        return
    if _is_unused_ready_with_qr(print_request):
        return
    if print_request.status == PrintRequestStatus.READY:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="QR code has already been claimed or is invalid",
        )
    _ensure_draft(print_request)


def _reopen_ready_request_for_modification(print_request: Print_Requests) -> bool:
    """Allow edits to an unclaimed READY request by returning it to DRAFT."""
    if print_request.status == PrintRequestStatus.DRAFT:
        return False
    if _is_unused_ready_with_qr(print_request):
        _reopen_ready_request_as_draft(print_request)
        return True
    if print_request.status == PrintRequestStatus.READY:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="QR code has already been claimed or is invalid",
        )
    _ensure_draft(print_request)
    return False


def _get_paper_size_or_404(
    session: Session,
    paper_size_id: int | None,
) -> Paper_Sizes:
    if paper_size_id is None:
        paper_size = session.exec(
            select(Paper_Sizes)
            .where(Paper_Sizes.is_active == True)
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
                Print_Prices.is_active == True, 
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
        total_file_size_bytes=sum(file_record.file_size or 0 for file_record in files),
        created_at=print_request.created_at,
        updated_at=print_request.updated_at,
        files=[FileRecordRead.model_validate(file_record) for file_record in files],
    )


def _build_claim_wait_response(
    print_request: Print_Requests,
    *,
    timed_out: bool,
) -> PrintRequestClaimWaitRead:
    now = datetime.now(UTC)
    claimed = (
        print_request.qr_claimed_at is not None
        or print_request.qr_used_at is not None
        or print_request.status
        in {PrintRequestStatus.PRINTING, PrintRequestStatus.COMPLETED}
    )
    expired = (
        print_request.status == PrintRequestStatus.READY
        and not claimed
        and is_qr_expired(print_request.qr_expires_at, now)
    )
    return PrintRequestClaimWaitRead(
        print_request_id=print_request.id or 0,
        status=print_request.status,
        total_cost_centavos=print_request.total_cost_centavos,
        claimed=claimed,
        expired=expired,
        timed_out=timed_out,
        qr_claimed_at=print_request.qr_claimed_at,
        qr_used_at=print_request.qr_used_at,
        qr_expires_at=print_request.qr_expires_at,
        claimed_by_printer_id=print_request.claimed_by_printer_id,
    )


def _has_duplicate_file_in_request(
    session: Session,
    print_request: Print_Requests,
    data: bytes,
) -> bool:
    if not CHECK_FOR_DUPLICATE_FILES or print_request.id is None:
        return False

    existing_files = print_request_sql.list_active_files(session, print_request.id)
    if not existing_files:
        return False

    with tempfile.TemporaryDirectory() as temp_dir:
        incoming_path = Path(temp_dir) / "upload"
        incoming_path.write_bytes(data)

        for existing_file in existing_files:
            if existing_file.file_size is not None and existing_file.file_size != len(data):
                continue
            if not existing_file.file_path:
                continue
            try:
                existing_path = storage.resolve_stored_path(existing_file.file_path)
                if existing_path.is_file() and filecmp.cmp(
                    incoming_path,
                    existing_path,
                    shallow=False,
                ):
                    return True
            except (OSError, storage.StorageError):
                logger.warning(
                    "Could not compare duplicate candidate for file record %s",
                    existing_file.id,
                )
    return False


def _ensure_file_size_within_limit(
    incoming_size_bytes: int,
) -> None:
    if incoming_size_bytes > MAX_FILE_SIZE_BYTES:
        limit_mib = MAX_FILE_SIZE_BYTES / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File size limit is {limit_mib:g} MiB.",
        )


def _ensure_request_size_within_limit(
    session: Session,
    print_request: Print_Requests,
    incoming_size_bytes: int,
) -> None:
    existing_size_bytes = (
        print_request_sql.get_active_file_size_bytes(session, print_request.id)
        if print_request.id is not None
        else 0
    )

    if existing_size_bytes + incoming_size_bytes > MAX_PRINT_REQUEST_SIZE_BYTES:
        limit_mib = MAX_PRINT_REQUEST_SIZE_BYTES / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=(
                f"Print request size limit is {limit_mib:g} MiB. "
                "Delete a file from this request before adding another."
            ),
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
        if print_request.status == PrintRequestStatus.READY:
            if not _is_unused_ready_with_qr(print_request):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="QR code has already been claimed or is invalid",
                )
            _reopen_ready_request_as_draft(print_request)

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
    request_status: PrintRequestStatus | None = Query(default=None, alias="status"),  # noqa: B008
    user: Users = Depends(require_registered_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> list[PrintRequestRead]:
    requests = print_request_sql.list_requests_for_user(
        session,
        user.id or 0,
        request_status,
    )
    for print_request in requests:
        _reopen_expired_unused_ready_if_needed(session, print_request)
    return [_serialize_request(session, print_request) for print_request in requests]


@router.get("/get_print_request/{print_request_id}", response_model=PrintRequestRead)
def get_print_request(
    print_request_id: int,
    user: Users = Depends(require_registered_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> PrintRequestRead:
    print_request = _get_owned_request_or_404(
        session,
        print_request_id,
        user.id or 0,
    )
    _reopen_expired_unused_ready_if_needed(session, print_request)
    return _serialize_request(session, print_request)


@router.post(
    "/upload_file",
    response_model=PrintRequestRead,
    status_code=status.HTTP_201_CREATED,
)
def upload_file(
    file: UploadFile = File(...),  # noqa: B008
    print_request_id: int | None = Form(default=None),
    paper_size_id: int | None = Form(default=None),
    color_mode: ColorMode = Form(default=ColorMode.COLOR),  # noqa: B008
    copies: int = Form(default=1, ge=1),
    user: Users = Depends(require_registered_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> PrintRequestRead:
    """
    Verify, price, and store a file immediately.

    Uses the caller's existing draft when `print_request_id` is omitted. If no draft
    exists but the user has a READY request with an unclaimed QR code (active or
    expired), that request is reopened as DRAFT and its QR token is invalidated.
    Otherwise a new draft is created. `paper_size_id` defaults to the first active
    paper size.
    """
    if print_request_id is not None:
        print_request = _get_owned_request_or_404(
            session,
            print_request_id,
            user.id or 0,
            for_update=True,
        )
        _ensure_upload_target(print_request)
    else:
        print_request = print_request_sql.get_draft_request_for_user(
            session,
            user.id or 0,
            for_update=True,
        )
        if print_request is None:
            ready_request = print_request_sql.get_latest_ready_request_for_user(
                session,
                user.id or 0,
                for_update=True,
            )
            if ready_request is not None and _is_unused_ready_with_qr(ready_request):
                print_request = ready_request
            else:
                print_request = Print_Requests(
                    user_id=user.id or 0,
                    status=PrintRequestStatus.DRAFT,
                    total_cost_centavos=0,
                )

    data = file.file.read()
    _ensure_file_size_within_limit(len(data))
    _ensure_request_size_within_limit(session, print_request, len(data))
    if _has_duplicate_file_in_request(session, print_request, data):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An identical file is already in this print request",
        )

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


@router.post("/generate_qr/{print_request_id}", response_model=PrintRequestQrRead)
def generate_qr(
    print_request_id: int,
    user: Users = Depends(require_registered_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> PrintRequestQrRead:
    """
    Finalize or refresh an unclaimed request, check credits, and return a new QR token.

    Only the token's hash and expiry are stored. The raw token is returned here
    for the client/frontend to render as a QR code. Calling this endpoint again
    replaces the previous unclaimed QR token and resets its expiry.
    """
    print_request = _get_owned_request_or_404(
        session,
        print_request_id,
        user.id or 0,
        for_update=True,
    )
    _reopen_expired_unused_ready_if_needed(
        session,
        print_request,
        commit=False,
    )
    if print_request.status == PrintRequestStatus.READY:
        if not _is_unused_ready_with_qr(print_request):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="QR code has already been claimed or is invalid",
            )
    else:
        _ensure_draft(print_request)

    active_files = print_request_sql.list_active_files(session, print_request_id)
    if not active_files:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Print request has no active files",
        )

    print_request_sql.recalculate_request_total(session, print_request)
    if user.credits_centavos < print_request.total_cost_centavos:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=(
                f"Insufficient credits: need {print_request.total_cost_centavos} centavos, "
                f"have {user.credits_centavos} centavos"
            ),
        )

    now = datetime.now(UTC)
    expires_at = now + timedelta(seconds=QR_CODE_TTL_SECONDS)
    qr_token = generate_qr_token()

    print_request.status = PrintRequestStatus.READY
    print_request.qr_token_hash = hash_qr_token(qr_token)
    print_request.qr_created_at = now
    print_request.qr_expires_at = expires_at
    print_request.qr_claimed_at = None
    print_request.qr_used_at = None
    print_request.claimed_by_printer_id = None
    print_request.updated_at = now
    session.add(print_request)
    session.commit()
    session.refresh(print_request)

    return PrintRequestQrRead(
        print_request_id=print_request.id or print_request_id,
        status=print_request.status,
        total_cost_centavos=print_request.total_cost_centavos,
        qr_token=qr_token,
        qr_created_at=now,
        qr_expires_at=expires_at,
    )


@router.get(
    "/wait_for_claim/{print_request_id}",
    response_model=PrintRequestClaimWaitRead,
)
def wait_for_claim(
    print_request_id: int,
    timeout_seconds: int = Query(
        default=LONG_POLL_TIMEOUT_SECONDS,
        ge=0,
        le=LONG_POLL_MAX_TIMEOUT_SECONDS,
    ),
    user: Users = Depends(require_registered_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> PrintRequestClaimWaitRead:
    """
    Long-poll until the request is claimed, expires, changes state, or times out.

    Returns immediately when the request already changed state. `timed_out`
    indicates the long-poll duration elapsed while still waiting for a claim.
    """
    deadline = time.monotonic() + timeout_seconds

    while True:
        session.rollback()
        print_request = _get_owned_request_or_404(
            session,
            print_request_id,
            user.id or 0,
        )
        if _reopen_expired_unused_ready_if_needed(session, print_request):
            return PrintRequestClaimWaitRead(
                print_request_id=print_request.id or 0,
                status=PrintRequestStatus.DRAFT,
                total_cost_centavos=print_request.total_cost_centavos,
                claimed=False,
                expired=True,
                timed_out=False,
            )
        if print_request.status == PrintRequestStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Print request does not have an active QR code",
            )

        response = _build_claim_wait_response(print_request, timed_out=False)
        should_wait = (
            print_request.status == PrintRequestStatus.READY
            and not response.claimed
            and not response.expired
        )
        session.rollback()

        if not should_wait:
            return response

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return response.model_copy(update={"timed_out": True})

        time.sleep(min(LONG_POLL_POLL_INTERVAL_SECONDS, remaining))


@router.patch(
    "/update_print_request_file/{print_request_id}/{file_id}",
    response_model=PrintRequestRead,
)
def update_print_request_file(
    print_request_id: int,
    file_id: int,
    data: FileRecordUpdate,
    user: Users = Depends(require_registered_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> PrintRequestRead:
    """Update a cart file's options and reprice it from the stored upload."""
    print_request = _get_owned_request_or_404(
        session,
        print_request_id,
        user.id or 0,
        for_update=True,
    )
    reopened = _reopen_expired_unused_ready_if_needed(
        session,
        print_request,
        commit=False,
    )
    reopened = _reopen_ready_request_for_modification(print_request) or reopened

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
        if reopened:
            session.commit()
            session.refresh(print_request)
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
    user: Users = Depends(require_registered_user),  # noqa: B008
    session: Session = Depends(get_session),  # noqa: B008
) -> PrintRequestRead:
    """Soft-delete a cart file, update the cart total, and remove its stored bytes."""
    print_request = _get_owned_request_or_404(
        session,
        print_request_id,
        user.id or 0,
        for_update=True,
    )
    _reopen_expired_unused_ready_if_needed(
        session,
        print_request,
        commit=False,
    )
    _reopen_ready_request_for_modification(print_request)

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
    file_record.deleted_at = datetime.now(UTC)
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
