from datetime import datetime, timezone

from sqlmodel import Session, func, select

from src.models.enums import FileStatus, PrintRequestStatus
from src.models.file_records import File_Records
from src.models.print_requests import Print_Requests


def list_requests_for_user(
    session: Session,
    user_id: int,
    status: PrintRequestStatus | None = None,
) -> list[Print_Requests]:
    statement = select(Print_Requests).where(Print_Requests.user_id == user_id)
    if status is not None:
        statement = statement.where(Print_Requests.status == status)
    statement = statement.order_by(Print_Requests.id.desc())  # type: ignore[arg-type]
    return list(session.exec(statement).all())


def get_draft_request_for_user(
    session: Session,
    user_id: int,
    *,
    for_update: bool = False,
) -> Print_Requests | None:
    statement = (
        select(Print_Requests)
        .where(
            Print_Requests.user_id == user_id,
            Print_Requests.status == PrintRequestStatus.DRAFT,
        )
        .order_by(Print_Requests.id.desc())  # type: ignore[arg-type]
    )
    if for_update:
        statement = statement.with_for_update()
    return session.exec(statement).first()


def get_latest_ready_request_for_user(
    session: Session,
    user_id: int,
    *,
    for_update: bool = False,
) -> Print_Requests | None:
    statement = (
        select(Print_Requests)
        .where(
            Print_Requests.user_id == user_id,
            Print_Requests.status == PrintRequestStatus.READY,
        )
        .order_by(Print_Requests.id.desc())  # type: ignore[arg-type]
    )
    if for_update:
        statement = statement.with_for_update()
    return session.exec(statement).first()


def get_request_for_user(
    session: Session,
    request_id: int,
    user_id: int,
    *,
    for_update: bool = False,
) -> Print_Requests | None:
    statement = select(Print_Requests).where(
        Print_Requests.id == request_id,
        Print_Requests.user_id == user_id,
    )
    if for_update:
        statement = statement.with_for_update()
    return session.exec(statement).first()


def list_active_files(session: Session, request_id: int) -> list[File_Records]:
    return list(
        session.exec(
            select(File_Records)
            .where(
                File_Records.print_requests_id == request_id,
                File_Records.status == FileStatus.AVAILABLE,
            )
            .order_by(File_Records.id)  # type: ignore[arg-type]
        ).all()
    )


def get_active_file_size_bytes(session: Session, request_id: int) -> int:
    total = session.exec(
        select(func.coalesce(func.sum(File_Records.file_size), 0)).where(
            File_Records.print_requests_id == request_id,
            File_Records.status == FileStatus.AVAILABLE,
        )
    ).one()
    return int(total or 0)


def get_active_file(
    session: Session,
    request_id: int,
    file_id: int,
) -> File_Records | None:
    return session.exec(
        select(File_Records).where(
            File_Records.id == file_id,
            File_Records.print_requests_id == request_id,
            File_Records.status == FileStatus.AVAILABLE,
        )
    ).first()


def recalculate_request_total(session: Session, request: Print_Requests) -> int:
    request_id = request.id
    if request_id is None:
        return 0

    total = session.exec(
        select(func.coalesce(func.sum(File_Records.subtotal_cost_centavos), 0)).where(
            File_Records.print_requests_id == request_id,
            File_Records.status == FileStatus.AVAILABLE,
        )
    ).one()
    request.total_cost_centavos = int(total or 0)
    request.updated_at = datetime.now(timezone.utc)
    session.add(request)
    return request.total_cost_centavos
