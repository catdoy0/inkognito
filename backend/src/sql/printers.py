from datetime import datetime

from sqlalchemy import update
from sqlmodel import Session, select

from src.models.enums import (
    FileStatus,
    PrinterStatus,
    PrintRequestStatus,
    TransactionType,
)
from src.models.file_records import File_Records
from src.models.paper_sizes import Paper_Sizes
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
) -> Print_Requests | None:
    return session.exec(
        select(Print_Requests).where(
            Print_Requests.qr_token_hash == hash_qr_token(qr_token)
        )
    ).first()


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
        session.commit()
    except (PrinterClaimConflictError, InsufficientPrinterCreditsError):
        raise
    except Exception:
        session.rollback()
        raise
