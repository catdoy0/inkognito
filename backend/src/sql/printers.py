from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import update
from sqlmodel import Session, select

from src.models.enums import (
    FileStatus,
    PrinterStatus,
    PrintJobStatus,
    PrintRequestStatus,
    TransactionType,
)
from src.models.file_records import File_Records
from src.models.paper_sizes import Paper_Sizes
from src.models.print_jobs import Print_Jobs
from src.models.print_requests import Print_Requests
from src.models.printers import Printers
from src.models.users import Users
from src.models.wallet_transactions import Wallet_Transactions
from src.modules.printer_auth import hash_device_token
from src.modules.qr import hash_qr_token


class PrinterClaimConflictError(Exception):
    """Raised when a QR request can no longer be claimed."""


class InsufficientPrinterCreditsError(Exception):
    """Raised when the user cannot pay for a printer claim."""


class PrintRequestNotFoundError(Exception):
    """Raised when a print request is missing or claimed by another printer."""


class PrintRequestStateError(Exception):
    """Raised when a print request cannot accept the reported result."""


def get_printer_by_device_token(
    session: Session,
    device_token: str,
) -> Printers | None:
    return session.exec(
        select(Printers).where(
            Printers.device_token_hash == hash_device_token(device_token),
            Printers.is_active == True,  # noqa: E712
            Printers.status != PrinterStatus.DISABLED,
        )
    ).first()


def get_print_request_by_qr_token(
    session: Session,
    qr_token: str,
    *,
    for_update: bool = False,
) -> Print_Requests | None:
    statement = select(Print_Requests).where(
        Print_Requests.qr_token_hash == hash_qr_token(qr_token)
    )
    if for_update:
        statement = statement.with_for_update()
    return session.exec(statement).first()


def list_active_files_with_paper_sizes(
    session: Session,
    print_request_id: int,
) -> list[tuple[File_Records, Paper_Sizes | None]]:
    statement = (
        select(File_Records, Paper_Sizes)
        .outerjoin(Paper_Sizes, Paper_Sizes.id == File_Records.paper_size_id) # type: ignore
        .where(
            File_Records.print_requests_id == print_request_id,
            File_Records.status == FileStatus.AVAILABLE,
        )
        .order_by(File_Records.id)  # type: ignore[arg-type]
    )
    return list(session.exec(statement).all())


def claim_print_request_and_debit(
    session: Session,
    *,
    print_request_id: int,
    user_id: int,
    printer_id: int,
    qr_token: str,
    total_cost_centavos: int,
    now: datetime,
) -> None:
    """Atomically consume a ready QR and charge its owner in one transaction."""
    qr_hash = hash_qr_token(qr_token)
    try:
        claim_result = session.exec(
            update(Print_Requests)
            .where(
                Print_Requests.id == print_request_id, # type: ignore
                Print_Requests.status == PrintRequestStatus.READY, # type: ignore
                Print_Requests.qr_token_hash == qr_hash, # type: ignore
                Print_Requests.qr_claimed_at.is_(None), # type: ignore
                Print_Requests.qr_used_at.is_(None), # type: ignore
                Print_Requests.qr_expires_at > now, # type: ignore
            )
            .values(
                status=PrintRequestStatus.PRINTING,
                qr_claimed_at=now,
                qr_used_at=now,
                claimed_by_printer_id=printer_id,
                total_cost_centavos=total_cost_centavos,
                updated_at=now,
            )
        )
        if claim_result.rowcount != 1:
            session.rollback()
            raise PrinterClaimConflictError

        debit_result = session.exec(
            update(Users)
            .where(
                Users.id == user_id, # type: ignore
                Users.credits_centavos >= total_cost_centavos, # type: ignore
            )
            .values(
                credits_centavos=Users.credits_centavos - total_cost_centavos,
                updated_at=now,
            )
        )
        if debit_result.rowcount != 1:
            session.rollback()
            raise InsufficientPrinterCreditsError

        session.add(
            Wallet_Transactions(
                user_id=user_id,
                amount_centavos=-total_cost_centavos,
                transaction_type=TransactionType.PRINT_PAYMENT,
                print_requests_id=print_request_id,
                processed_by=None,
                description=(
                    f"Print request {print_request_id} claimed by printer {printer_id}"
                ),
            )
        )
        session.add(
            Print_Jobs(
                print_request_id=print_request_id,
                printer_id=printer_id,
                status=PrintJobStatus.PRINTING,
                started_at=now,
            )
        )
        session.commit()
    except (PrinterClaimConflictError, InsufficientPrinterCreditsError):
        raise
    except Exception:
        session.rollback()
        raise


def record_print_result(
    session: Session,
    *,
    printer_id: int,
    print_request_id: int,
    status: Literal["COMPLETED", "FAILED"],
    cups_job_id: str | None = None,
    message: str | None = None,
) -> tuple[Print_Requests, Print_Jobs]:
    """Record a kiosk print result and update the request atomically.

    Repeating the same result is idempotent; a conflicting terminal result is
    rejected so two printers or stale clients cannot rewrite history.
    """
    print_request = session.exec(
        select(Print_Requests)
        .where(Print_Requests.id == print_request_id)
        .with_for_update()
    ).first()
    if (
        print_request is None
        or print_request.claimed_by_printer_id != printer_id
    ):
        raise PrintRequestNotFoundError

    target_request_status = (
        PrintRequestStatus.COMPLETED
        if status == "COMPLETED"
        else PrintRequestStatus.CANCELLED
    )
    target_job_status = (
        PrintJobStatus.COMPLETED
        if status == "COMPLETED"
        else PrintJobStatus.FAILED
    )

    existing_job = session.exec(
        select(Print_Jobs)
        .where(
            Print_Jobs.print_request_id == print_request_id,
            Print_Jobs.printer_id == printer_id,
        )
        .order_by(Print_Jobs.id.desc())  # type: ignore[arg-type]
    ).first()

    if print_request.status == target_request_status:
        if existing_job is None:
            existing_job = Print_Jobs(
                print_request_id=print_request_id,
                printer_id=printer_id,
                status=target_job_status,
                cups_job_id=cups_job_id,
                message=message,
                completed_at=datetime.now(UTC),
            )
            session.add(existing_job)
            session.commit()
            session.refresh(existing_job)
        return print_request, existing_job

    if print_request.status != PrintRequestStatus.PRINTING:
        raise PrintRequestStateError(
            f"Print request {print_request_id} is {print_request.status.value}, "
            "not PRINTING"
        )

    now = datetime.now(UTC)
    result = session.exec(
        update(Print_Requests)
        .where(
            Print_Requests.id == print_request_id,  # type: ignore[arg-type]
            Print_Requests.status == PrintRequestStatus.PRINTING,  # type: ignore[arg-type]
            Print_Requests.claimed_by_printer_id == printer_id,  # type: ignore[arg-type]
        )
        .values(
            status=target_request_status,
            updated_at=now,
        )
    )
    if result.rowcount != 1:
        session.rollback()
        raise PrintRequestStateError(
            f"Print request {print_request_id} changed before the result was recorded"
        )

    if existing_job is None:
        job = Print_Jobs(
            print_request_id=print_request_id,
            printer_id=printer_id,
            status=target_job_status,
            cups_job_id=cups_job_id,
            message=message,
            started_at=print_request.qr_claimed_at,
            completed_at=now,
        )
        session.add(job)
    else:
        job = existing_job
        job.status = target_job_status
        if cups_job_id is not None:
            job.cups_job_id = cups_job_id
        job.message = message
        job.completed_at = now
        job.updated_at = now
        session.add(job)

    try:
        session.commit()
    except Exception:
        session.rollback()
        raise
    session.refresh(print_request)
    session.refresh(job)
    return print_request, job
