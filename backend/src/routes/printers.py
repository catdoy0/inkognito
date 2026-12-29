import hashlib
import json
import logging
from datetime import UTC, datetime
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlmodel import Session

from src.config import MAX_PRINT_REQUEST_SIZE_BYTES
from src.database import get_session
from src.models.enums import PrinterStatus, PrintRequestStatus
from src.models.file_records import File_Records
from src.models.paper_sizes import Paper_Sizes
from src.models.print_requests import Print_Requests
from src.models.printers import Printers
from src.modules import storage
from src.modules.qr import is_qr_expired
from src.schemas.printers import (
    PrinterStatusUpdateRequest,
    PrintRequestClaimRequest,
    PrintResultRequest,
    PrintResultResponse,
)
from src.sql import printers as printer_sql

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/printers", tags=["printers"])


def _get_authenticated_printer(
    session: Session,
    device_token: str,
) -> Printers:
    printer = printer_sql.get_printer_by_device_token(
        session,
        device_token,
    )
    if printer is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid printer device token",
        )
    return printer


@router.post("/status")
def set_printer_status(
    data: PrinterStatusUpdateRequest,
    session: Session = Depends(get_session),  # noqa: B008
) -> dict[str, int | str]:
    printer = _get_authenticated_printer(session, data.device_token)
    printer.status = PrinterStatus(data.status)
    printer.last_status_at = datetime.now(UTC)
    printer.updated_at = datetime.now(UTC)
    session.add(printer)
    session.commit()
    return {"printer_id": printer.id or 0, "status": printer.status.value}


def _build_print_archive(
    print_request: Print_Requests,
    printer: Printers,
    active_files: list[tuple[File_Records, Paper_Sizes | None]],
) -> tuple[bytes, int, int]:
    """Build a bounded ZIP of stored files and the settings the kiosk needs."""
    buffer = BytesIO()
    manifest_files: list[dict[str, object]] = []
    total_file_size_bytes = 0
    total_cost_centavos = sum(
        file_record.subtotal_cost_centavos
        for file_record, _paper_size in active_files
    )

    try:
        with ZipFile(
            buffer,
            mode="w",
            compression=ZIP_DEFLATED,
            compresslevel=1,
        ) as archive:
            for file_record, paper_size in active_files:
                if not file_record.file_path:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"Stored path is missing for file record {file_record.id}",
                    )
                try:
                    file_bytes = storage.read_file(file_record.file_path)
                except storage.StorageError as exc:
                    logger.exception("Could not read file record %s", file_record.id)
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="A print file is unavailable on the server",
                    ) from exc

                total_file_size_bytes += len(file_bytes)
                if total_file_size_bytes > MAX_PRINT_REQUEST_SIZE_BYTES:
                    raise HTTPException(
                        status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                        detail="Print request exceeds the 25 MiB file-size limit",
                    )

                safe_filename = storage.normalize_original_filename(
                    file_record.original_filename
                )
                archive_path = f"files/{file_record.id}_{safe_filename}"
                archive.writestr(archive_path, file_bytes)

                if paper_size is None:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"Paper size is missing for file record {file_record.id}",
                    )
                manifest_files.append(
                    {
                        "file_id": file_record.id,
                        "archive_path": archive_path,
                        "original_filename": safe_filename,
                        "mime_type": file_record.mime_type,
                        "file_size_bytes": len(file_bytes),
                        "sha256": hashlib.sha256(file_bytes).hexdigest(),
                        "copies": file_record.copies,
                        "page_count": file_record.page_count,
                        "paper_size": {
                            "id": paper_size.id,
                            "name": paper_size.name,
                            "width_in": str(paper_size.width_in),
                            "height_in": str(paper_size.height_in),
                        },
                        "color_mode": file_record.color_mode.value,
                        "subtotal_cost_centavos": file_record.subtotal_cost_centavos,
                    }
                )

            manifest = {
                "print_request_id": print_request.id,
                "printer_id": printer.id,
                "claimed_at": datetime.now(UTC).isoformat(),
                "total_cost_centavos": total_cost_centavos,
                "total_file_size_bytes": total_file_size_bytes,
                "files": manifest_files,
            }
            archive.writestr(
                "manifest.json",
                json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
            )
    except HTTPException:
        raise
    except OSError as exc:
        logger.exception("Could not build print archive for request %s", print_request.id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not prepare print files",
        ) from exc

    return buffer.getvalue(), total_file_size_bytes, total_cost_centavos


@router.post("/claim_print_request")
def claim_print_request(
    data: PrintRequestClaimRequest,
    session: Session = Depends(get_session),  # noqa: B008
) -> Response:
    """Atomically claim a QR request, debit credits, and return its print ZIP."""
    printer = _get_authenticated_printer(session, data.device_token)
    print_request = printer_sql.get_print_request_by_qr_token(
        session,
        data.qr_token,
        for_update=True,
    )
    if print_request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="QR code is invalid",
        )
    if print_request.status != PrintRequestStatus.READY:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Print request is not ready to be claimed",
        )
    if print_request.qr_claimed_at is not None or print_request.qr_used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="QR code has already been claimed",
        )
    if is_qr_expired(print_request.qr_expires_at):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="QR code has expired",
        )

    active_files = printer_sql.list_active_files_with_paper_sizes(
        session,
        print_request.id or 0,
    )
    if not active_files:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Print request has no active files",
        )

    archive_bytes, total_file_size_bytes, total_cost_centavos = _build_print_archive(
        print_request,
        printer,
        active_files,
    )
    if total_file_size_bytes > MAX_PRINT_REQUEST_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Print request exceeds the 25 MiB file-size limit",
        )

    now = datetime.now(UTC)
    if is_qr_expired(print_request.qr_expires_at, now):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="QR code has expired",
        )
    try:
        printer_sql.claim_print_request_and_debit(
            session,
            print_request_id=print_request.id or 0,
            user_id=print_request.user_id,
            printer_id=printer.id or 0,
            qr_token=data.qr_token,
            total_cost_centavos=total_cost_centavos,
            now=now,
        )
    except printer_sql.PrinterClaimConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Print request changed before it could be claimed",
        ) from exc
    except printer_sql.InsufficientPrinterCreditsError as exc:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Insufficient credits to claim this print request",
        ) from exc

    return Response(
        content=archive_bytes,
        media_type="application/zip",
        headers={
            "Content-Disposition": (
                f'attachment; filename="inkognito-print-{print_request.id}.zip"'
            ),
            "X-Print-Request-ID": str(print_request.id),
            "X-Printer-ID": str(printer.id),
        },
    )


@router.post("/report_print_result", response_model=PrintResultResponse)
def report_print_result(
    data: PrintResultRequest,
    session: Session = Depends(get_session),  # noqa: B008
) -> PrintResultResponse:
    """Record whether a claimed print request completed or failed on the kiosk."""
    printer = _get_authenticated_printer(session, data.device_token)
    try:
        print_request, job = printer_sql.record_print_result(
            session,
            printer_id=printer.id or 0,
            print_request_id=data.print_request_id,
            status=data.status,
            cups_job_id=data.cups_job_id,
            message=data.message,
        )
    except printer_sql.PrintRequestNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Claimed print request not found for this printer",
        ) from exc
    except printer_sql.PrintRequestStateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    return PrintResultResponse(
        print_request_id=print_request.id or data.print_request_id,
        printer_id=printer.id or 0,
        print_request_status=print_request.status,
        job_status=job.status,
        cups_job_id=job.cups_job_id,
        message=job.message,
    )
