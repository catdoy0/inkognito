import hashlib
import json
import threading
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from io import BytesIO
from types import SimpleNamespace
from zipfile import ZipFile

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import update
from sqlmodel import Session, SQLModel, create_engine, select

import src.models  # noqa: F401
from src.database import get_session
from src.models.enums import (
    ColorMode,
    PrinterStatus,
    PrintJobStatus,
    PrintRequestStatus,
    TransactionType,
    UserRole,
)
from src.models.file_records import File_Records
from src.models.paper_sizes import Paper_Sizes
from src.models.print_jobs import Print_Jobs
from src.models.printers import Printers
from src.models.print_prices import Print_Prices
from src.models.print_requests import Print_Requests
from src.models.users import Users
from src.models.wallet_transactions import Wallet_Transactions
from src.modules import storage
from src.modules.auth.dependencies import require_registered_user
from src.modules.printer_auth import hash_device_token
from src.modules.qr import hash_qr_token
from src.routes import print_requests as print_request_routes
from src.routes import printers as printer_routes
from src.routes.printers import router as printers_router
from src.routes.print_requests import router as print_requests_router


def _png_bytes(color: tuple[int, int, int]) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (10, 10), color).save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def qr_env(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'qr-test.db'}",
        connect_args={"check_same_thread": False, "timeout": 5},
    )
    SQLModel.metadata.create_all(engine)
    monkeypatch.setattr(storage, "STORAGE_DIR", tmp_path / "uploads")

    with Session(engine) as session:
        user1 = Users(
            email="qr-one@example.com",
            role=UserRole.USER,
            credits_centavos=5000,
        )
        user2 = Users(
            email="qr-two@example.com",
            role=UserRole.USER,
            credits_centavos=5000,
        )
        printer_token = "test-printer-device-token"
        printer = Printers(
            name="Test kiosk",
            cups_printer_name="Test_CUPS",
            device_token_hash=hash_device_token(printer_token),
            status=PrinterStatus.ONLINE,
        )
        paper = Paper_Sizes(
            name="US Letter",
            price_increase_centavos=0,
            width_in=Decimal("8.50"),
            height_in=Decimal("11.00"),
            is_active=True,
        )
        session.add_all([user1, user2, printer, paper])
        session.flush()
        session.add_all(
            [
                Print_Prices(
                    color_mode=ColorMode.BLACK_AND_WHITE,
                    min_coverage=Decimal("0"),
                    max_coverage=None,
                    price_per_page_centavos=500,
                    is_active=True,
                ),
                Print_Prices(
                    color_mode=ColorMode.COLOR,
                    min_coverage=Decimal("0"),
                    max_coverage=None,
                    price_per_page_centavos=1500,
                    is_active=True,
                ),
            ]
        )
        session.commit()
        ids = SimpleNamespace(
            engine=engine,
            user1_id=user1.id,
            user2_id=user2.id,
            printer_id=printer.id,
            printer_token=printer_token,
            paper_id=paper.id,
        )

    state = {"user_id": ids.user1_id}
    app = FastAPI()
    app.include_router(print_requests_router)
    app.include_router(printers_router)

    def override_get_session():
        with Session(engine) as session:
            yield session

    def override_user():
        with Session(engine) as session:
            user = session.get(Users, state["user_id"])
            assert user is not None
            return user

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[require_registered_user] = override_user

    ids.app = app
    ids.client = TestClient(app)
    ids.state = state
    return ids


def _upload_png(
    qr_env,
    color: tuple[int, int, int],
    print_request_id: int | None = None,
) -> dict:
    data = {
        "paper_size_id": str(qr_env.paper_id),
        "color_mode": "COLOR",
    }
    if print_request_id is not None:
        data["print_request_id"] = str(print_request_id)
    response = qr_env.client.post(
        "/print-requests/upload_file",
        files={"file": ("test.png", _png_bytes(color), "image/png")},
        data=data,
    )
    assert response.status_code == 201
    return response.json()


def _claim_print_request(qr_env, qr_token: str, printer_token: str | None = None):
    token = printer_token or qr_env.printer_token
    return qr_env.client.post(
        "/printers/claim_print_request",
        json={"qr_token": qr_token, "device_token": token},
    )


def test_generate_qr_requires_draft_files_credits_and_owner(qr_env):
    client = qr_env.client
    uploaded = _upload_png(qr_env, (255, 255, 255))
    request_id = uploaded["id"]
    assert uploaded["total_cost_centavos"] == 1500

    draft_wait = client.get(
        f"/print-requests/wait_for_claim/{request_id}?timeout_seconds=0"
    )
    assert draft_wait.status_code == 409

    with Session(qr_env.engine) as session:
        user = session.get(Users, qr_env.user1_id)
        assert user is not None
        user.credits_centavos = 1000
        session.add(user)
        session.commit()

    insufficient = client.post(f"/print-requests/generate_qr/{request_id}")
    assert insufficient.status_code == 402
    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.DRAFT
        assert record.qr_token_hash is None
        assert record.qr_expires_at is None

    qr_env.state["user_id"] = qr_env.user2_id
    assert client.post(f"/print-requests/generate_qr/{request_id}").status_code == 404

    with Session(qr_env.engine) as session:
        empty_draft = Print_Requests(
            user_id=qr_env.user2_id,
            status=PrintRequestStatus.DRAFT,
        )
        session.add(empty_draft)
        session.commit()
        session.refresh(empty_draft)
        empty_request_id = empty_draft.id

    empty = client.post(f"/print-requests/generate_qr/{empty_request_id}")
    assert empty.status_code == 422
    assert empty.json()["detail"] == "Print request has no active files"

    qr_env.state["user_id"] = qr_env.user1_id
    with Session(qr_env.engine) as session:
        user = session.get(Users, qr_env.user1_id)
        assert user is not None
        user.credits_centavos = 5000
        session.add(user)
        session.commit()

    generated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert generated.status_code == 200
    body = generated.json()
    assert body["print_request_id"] == request_id
    assert body["status"] == PrintRequestStatus.READY.value
    assert body["total_cost_centavos"] == 1500

    first_token = body["qr_token"]
    assert len(first_token) == 22
    first_created_at = datetime.fromisoformat(body["qr_created_at"])
    first_expires_at = datetime.fromisoformat(body["qr_expires_at"])
    assert first_expires_at - first_created_at == timedelta(
        seconds=print_request_routes.QR_CODE_TTL_SECONDS
    )

    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.READY
        assert record.qr_token_hash == hash_qr_token(first_token)
        assert record.qr_token_hash != first_token
        assert record.qr_created_at is not None
        assert record.qr_expires_at is not None
        assert record.qr_claimed_at is None
        assert record.qr_used_at is None

    fetched = client.get(f"/print-requests/get_print_request/{request_id}")
    assert fetched.status_code == 200
    fetched_body = fetched.json()
    assert fetched_body["status"] == PrintRequestStatus.READY.value
    assert "qr_token" not in fetched_body
    assert "qr_token_hash" not in fetched_body

    regenerated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert regenerated.status_code == 200
    second_body = regenerated.json()
    second_token = second_body["qr_token"]
    assert second_token != first_token
    second_created_at = datetime.fromisoformat(second_body["qr_created_at"])
    second_expires_at = datetime.fromisoformat(second_body["qr_expires_at"])
    assert second_expires_at - second_created_at == timedelta(
        seconds=print_request_routes.QR_CODE_TTL_SECONDS
    )
    assert second_expires_at > first_expires_at
    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.READY
        assert record.qr_token_hash == hash_qr_token(second_token)
        assert record.qr_token_hash != hash_qr_token(first_token)
        assert record.qr_expires_at is not None
        record.qr_created_at = datetime.now(UTC) - timedelta(seconds=11)
        session.add(record)
        session.commit()

    older_retry = client.post(f"/print-requests/generate_qr/{request_id}")
    assert older_retry.status_code == 200
    assert older_retry.json()["qr_token"] not in {first_token, second_token}


def test_upload_new_file_reopens_active_ready_request_as_draft(qr_env):
    client = qr_env.client
    first = _upload_png(qr_env, (255, 255, 255))
    request_id = first["id"]
    first_qr = client.post(f"/print-requests/generate_qr/{request_id}")
    assert first_qr.status_code == 200
    first_token = first_qr.json()["qr_token"]
    first_token_hash = hash_qr_token(first_token)

    second = _upload_png(qr_env, (0, 0, 0))
    assert second["id"] == request_id
    assert second["status"] == PrintRequestStatus.DRAFT.value
    assert len(second["files"]) == 2
    assert second["total_cost_centavos"] == 3000

    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.DRAFT
        assert record.qr_token_hash is None
        assert record.qr_created_at is None
        assert record.qr_expires_at is None
        assert record.qr_claimed_at is None
        assert record.qr_used_at is None
        assert record.claimed_by_printer_id is None

    second_qr = client.post(f"/print-requests/generate_qr/{request_id}")
    assert second_qr.status_code == 200
    second_token = second_qr.json()["qr_token"]
    assert second_token != first_token
    assert hash_qr_token(second_token) != first_token_hash

    third = _upload_png(qr_env, (128, 128, 128), print_request_id=request_id)
    assert third["id"] == request_id
    assert third["status"] == PrintRequestStatus.DRAFT.value
    assert len(third["files"]) == 3
    assert third["total_cost_centavos"] == 4500

    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.DRAFT
        assert record.qr_token_hash is None
        assert record.qr_expires_at is None


def test_update_and_delete_reopen_active_ready_request_as_draft(qr_env):
    client = qr_env.client
    uploaded = _upload_png(qr_env, (255, 255, 255))
    request_id = uploaded["id"]
    file_id = uploaded["files"][0]["id"]

    generated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert generated.status_code == 200

    updated = client.patch(
        f"/print-requests/update_print_request_file/{request_id}/{file_id}",
        json={"copies": 2},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == PrintRequestStatus.DRAFT.value
    assert updated.json()["files"][0]["copies"] == 2
    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.DRAFT
        assert record.qr_token_hash is None
        assert record.qr_expires_at is None

    regenerated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert regenerated.status_code == 200

    deleted = client.delete(
        f"/print-requests/delete_print_request_file/{request_id}/{file_id}"
    )
    assert deleted.status_code == 200
    assert deleted.json()["status"] == PrintRequestStatus.DRAFT.value
    assert deleted.json()["files"] == []
    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.DRAFT
        assert record.qr_token_hash is None
        assert record.qr_expires_at is None


def test_failed_upload_does_not_invalidate_active_qr(qr_env):
    client = qr_env.client
    white_png = _png_bytes((255, 255, 255))
    first = _upload_png(qr_env, (255, 255, 255))
    request_id = first["id"]
    generated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert generated.status_code == 200
    token_hash = hash_qr_token(generated.json()["qr_token"])

    duplicate = client.post(
        "/print-requests/upload_file",
        files={"file": ("duplicate.png", white_png, "image/png")},
        data={"paper_size_id": str(qr_env.paper_id), "color_mode": "COLOR"},
    )
    assert duplicate.status_code == 409

    corrupt = client.post(
        "/print-requests/upload_file",
        files={"file": ("corrupt.png", b"not an image", "image/png")},
        data={"paper_size_id": str(qr_env.paper_id), "color_mode": "COLOR"},
    )
    assert corrupt.status_code == 400

    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.READY
        assert record.qr_token_hash == token_hash
        assert record.qr_expires_at is not None


def _expire_qr(qr_env, request_id: int) -> None:
    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        record.qr_expires_at = datetime.now(UTC) - timedelta(seconds=1)
        session.add(record)
        session.commit()


def test_expired_unused_qr_reopens_as_draft_on_upload(qr_env):
    client = qr_env.client
    first = _upload_png(qr_env, (255, 255, 255))
    request_id = first["id"]
    generated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert generated.status_code == 200
    old_token = generated.json()["qr_token"]
    _expire_qr(qr_env, request_id)

    reopened = _upload_png(qr_env, (0, 0, 0))
    assert reopened["id"] == request_id
    assert reopened["status"] == PrintRequestStatus.DRAFT.value
    assert len(reopened["files"]) == 2
    assert reopened["total_cost_centavos"] == 3000

    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.DRAFT
        assert record.qr_token_hash is None
        assert record.qr_created_at is None
        assert record.qr_expires_at is None
        files = session.exec(
            select(File_Records).where(File_Records.print_requests_id == request_id)
        ).all()
        assert len(files) == 2

    regenerated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert regenerated.status_code == 200
    assert regenerated.json()["qr_token"] != old_token


def test_expired_unused_qr_reopens_on_read_and_direct_regenerate(qr_env):
    client = qr_env.client
    first = _upload_png(qr_env, (255, 255, 255))
    request_id = first["id"]
    generated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert generated.status_code == 200
    _expire_qr(qr_env, request_id)

    fetched = client.get(f"/print-requests/get_print_request/{request_id}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == PrintRequestStatus.DRAFT.value
    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.DRAFT
        assert record.qr_token_hash is None
        assert record.qr_expires_at is None

    regenerated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert regenerated.status_code == 200
    assert regenerated.json()["status"] == PrintRequestStatus.READY.value

    _expire_qr(qr_env, request_id)
    direct = client.post(f"/print-requests/generate_qr/{request_id}")
    assert direct.status_code == 200
    assert direct.json()["status"] == PrintRequestStatus.READY.value


def test_expired_reopen_does_not_overwrite_concurrently_claimed_request(qr_env):
    uploaded = _upload_png(qr_env, (255, 255, 255))
    request_id = uploaded["id"]
    generated = qr_env.client.post(f"/print-requests/generate_qr/{request_id}")
    assert generated.status_code == 200
    _expire_qr(qr_env, request_id)

    claimed_at = datetime.now(UTC)
    with Session(qr_env.engine, expire_on_commit=False) as session:
        stale = session.get(Print_Requests, request_id)
        assert stale is not None
        assert stale.status == PrintRequestStatus.READY
        assert stale.qr_expires_at is not None

        # Simulate a claim committing after this session loaded the READY row.
        session.exec(
            update(Print_Requests)
            .where(Print_Requests.id == request_id)  # type: ignore[arg-type]
            .values(
                status=PrintRequestStatus.PRINTING,
                qr_claimed_at=claimed_at,
                qr_used_at=claimed_at,
            )
            .execution_options(synchronize_session=False)
        )
        session.commit()
        assert stale.status == PrintRequestStatus.READY

        reopened = print_request_routes._reopen_expired_unused_ready_if_needed(
            session,
            stale,
        )
        assert reopened is False
        assert stale.status == PrintRequestStatus.PRINTING
        assert stale.qr_claimed_at is not None
        assert stale.qr_used_at is not None
        assert stale.qr_token_hash == hash_qr_token(generated.json()["qr_token"])


def test_claimed_ready_request_cannot_be_reopened(qr_env):
    client = qr_env.client
    first = _upload_png(qr_env, (255, 255, 255))
    request_id = first["id"]
    generated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert generated.status_code == 200

    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        record.qr_claimed_at = datetime.now(UTC)
        session.add(record)
        session.commit()

    locked = client.post(
        "/print-requests/upload_file",
        files={"file": ("black.png", _png_bytes((0, 0, 0)), "image/png")},
        data={
            "print_request_id": str(request_id),
            "paper_size_id": str(qr_env.paper_id),
            "color_mode": "COLOR",
        },
    )
    assert locked.status_code == 409
    assert locked.json()["detail"] == "QR code has already been claimed or is invalid"
    regenerate_claimed = client.post(f"/print-requests/generate_qr/{request_id}")
    assert regenerate_claimed.status_code == 409
    assert regenerate_claimed.json()["detail"] == (
        "QR code has already been claimed or is invalid"
    )


def test_printer_claim_authenticates_debits_once_and_returns_print_archive(qr_env):
    first_bytes = _png_bytes((255, 255, 255))
    second_bytes = _png_bytes((0, 0, 0))
    uploaded = _upload_png(qr_env, (255, 255, 255))
    request_id = uploaded["id"]
    appended = _upload_png(qr_env, (0, 0, 0), print_request_id=request_id)
    assert len(appended["files"]) == 2

    generated = qr_env.client.post(f"/print-requests/generate_qr/{request_id}")
    assert generated.status_code == 200
    qr_token = generated.json()["qr_token"]

    claimed = _claim_print_request(qr_env, qr_token)
    assert claimed.status_code == 200
    assert claimed.headers["content-type"] == "application/zip"
    assert claimed.headers["x-print-request-id"] == str(request_id)
    assert claimed.headers["x-printer-id"] == str(qr_env.printer_id)

    with ZipFile(BytesIO(claimed.content)) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        assert manifest["print_request_id"] == request_id
        assert manifest["printer_id"] == qr_env.printer_id
        assert manifest["total_cost_centavos"] == 3000
        assert manifest["total_file_size_bytes"] == len(first_bytes) + len(second_bytes)
        assert len(manifest["files"]) == 2
        for entry, expected_bytes in zip(
            manifest["files"],
            (first_bytes, second_bytes),
            strict=True,
        ):
            assert archive.read(entry["archive_path"]) == expected_bytes
            assert entry["sha256"] == hashlib.sha256(expected_bytes).hexdigest()
            assert entry["copies"] == 1
            assert entry["color_mode"] == ColorMode.COLOR.value

    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.PRINTING
        assert record.qr_claimed_at is not None
        assert record.qr_used_at is not None
        assert record.claimed_by_printer_id == qr_env.printer_id

        user = session.get(Users, qr_env.user1_id)
        assert user is not None
        assert user.credits_centavos == 2000

        transactions = session.exec(
            select(Wallet_Transactions).where(
                Wallet_Transactions.print_requests_id == request_id
            )
        ).all()
        assert len(transactions) == 1
        assert transactions[0].amount_centavos == -3000
        assert transactions[0].transaction_type == TransactionType.PRINT_PAYMENT

        jobs = session.exec(
            select(Print_Jobs).where(Print_Jobs.print_request_id == request_id)
        ).all()
        assert len(jobs) == 1
        assert jobs[0].printer_id == qr_env.printer_id
        assert jobs[0].status == PrintJobStatus.PRINTING
        assert jobs[0].started_at is not None
        assert jobs[0].completed_at is None

    duplicate_claim = _claim_print_request(qr_env, qr_token)
    assert duplicate_claim.status_code == 409


def test_printer_claim_rejects_bad_auth_qr_expiry_and_insufficient_credits(qr_env):
    uploaded = _upload_png(qr_env, (255, 255, 255))
    request_id = uploaded["id"]
    generated = qr_env.client.post(f"/print-requests/generate_qr/{request_id}")
    qr_token = generated.json()["qr_token"]

    no_auth = qr_env.client.post(
        "/printers/claim_print_request",
        json={"qr_token": qr_token},
    )
    assert no_auth.status_code == 422
    bad_printer = _claim_print_request(qr_env, qr_token, "x" * 43)
    assert bad_printer.status_code == 401
    bad_qr = _claim_print_request(qr_env, "not-a-valid-qr-token")
    assert bad_qr.status_code == 404

    with Session(qr_env.engine) as session:
        user = session.get(Users, qr_env.user1_id)
        assert user is not None
        user.credits_centavos = 1000
        session.add(user)
        session.commit()

    insufficient = _claim_print_request(qr_env, qr_token)
    assert insufficient.status_code == 402
    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.READY
        assert record.qr_claimed_at is None
        assert session.exec(select(Wallet_Transactions)).all() == []

        record.qr_expires_at = datetime.now(UTC) - timedelta(seconds=1)
        session.add(record)
        session.commit()

    expired = _claim_print_request(qr_env, qr_token)
    assert expired.status_code == 410
    with Session(qr_env.engine) as session:
        user = session.get(Users, qr_env.user1_id)
        assert user is not None
        assert user.credits_centavos == 1000


def test_printer_claim_returns_gone_if_qr_expires_during_archive_build(qr_env, monkeypatch):
    uploaded = _upload_png(qr_env, (255, 255, 255))
    request_id = uploaded["id"]
    generated = qr_env.client.post(f"/print-requests/generate_qr/{request_id}")
    qr_token = generated.json()["qr_token"]
    real_now = datetime.now(UTC)

    class _ExpiredDuringBuildDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            moment = real_now + timedelta(minutes=10)
            if tz is None:
                return moment.replace(tzinfo=None)
            return moment.astimezone(tz)

    monkeypatch.setattr(printer_routes, "datetime", _ExpiredDuringBuildDatetime)

    expired = _claim_print_request(qr_env, qr_token)
    assert expired.status_code == 410
    assert expired.json()["detail"] == "QR code has expired"

    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.READY
        assert record.qr_claimed_at is None
        assert record.qr_used_at is None
        user = session.get(Users, qr_env.user1_id)
        assert user is not None
        assert user.credits_centavos == 5000
        assert session.exec(select(Wallet_Transactions)).all() == []
        assert session.exec(select(Print_Jobs)).all() == []


def test_printer_report_print_result_updates_request_job_and_is_idempotent(qr_env):
    uploaded = _upload_png(qr_env, (255, 255, 255))
    request_id = uploaded["id"]
    generated = qr_env.client.post(f"/print-requests/generate_qr/{request_id}")
    qr_token = generated.json()["qr_token"]
    assert _claim_print_request(qr_env, qr_token).status_code == 200

    bad_auth = qr_env.client.post(
        "/printers/report_print_result",
        json={
            "device_token": "x" * 43,
            "print_request_id": request_id,
            "status": "COMPLETED",
        },
    )
    assert bad_auth.status_code == 401

    reported = qr_env.client.post(
        "/printers/report_print_result",
        json={
            "device_token": qr_env.printer_token,
            "print_request_id": request_id,
            "status": "COMPLETED",
            "cups_job_id": "cups-42",
            "message": "Printed 1 page",
        },
    )
    assert reported.status_code == 200
    body = reported.json()
    assert body == {
        "print_request_id": request_id,
        "printer_id": qr_env.printer_id,
        "print_request_status": "COMPLETED",
        "job_status": "COMPLETED",
        "cups_job_id": "cups-42",
        "message": "Printed 1 page",
    }

    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.COMPLETED
        jobs = session.exec(
            select(Print_Jobs).where(Print_Jobs.print_request_id == request_id)
        ).all()
        assert len(jobs) == 1
        assert jobs[0].status == PrintJobStatus.COMPLETED
        assert jobs[0].cups_job_id == "cups-42"
        assert jobs[0].completed_at is not None

    repeated = qr_env.client.post(
        "/printers/report_print_result",
        json={
            "device_token": qr_env.printer_token,
            "print_request_id": request_id,
            "status": "COMPLETED",
            "cups_job_id": "cups-42",
        },
    )
    assert repeated.status_code == 200
    assert repeated.json()["print_request_status"] == "COMPLETED"

    conflicting = qr_env.client.post(
        "/printers/report_print_result",
        json={
            "device_token": qr_env.printer_token,
            "print_request_id": request_id,
            "status": "FAILED",
            "message": "Too late",
        },
    )
    assert conflicting.status_code == 409

    missing = qr_env.client.post(
        "/printers/report_print_result",
        json={
            "device_token": qr_env.printer_token,
            "print_request_id": 999999,
            "status": "COMPLETED",
        },
    )
    assert missing.status_code == 404

    other_upload = _upload_png(qr_env, (0, 0, 0))
    other_id = other_upload["id"]
    other_qr = qr_env.client.post(
        f"/print-requests/generate_qr/{other_id}"
    ).json()["qr_token"]
    assert _claim_print_request(qr_env, other_qr).status_code == 200

    with Session(qr_env.engine) as session:
        other_printer = Printers(
            name="Other kiosk",
            cups_printer_name="Other_CUPS",
            device_token_hash=hash_device_token("other-printer-token-value"),
            status=PrinterStatus.ONLINE,
        )
        session.add(other_printer)
        session.commit()

    wrong_printer = qr_env.client.post(
        "/printers/report_print_result",
        json={
            "device_token": "other-printer-token-value",
            "print_request_id": other_id,
            "status": "FAILED",
            "message": "Paper jam",
        },
    )
    # The token belongs to another printer, so it cannot report this request.
    assert wrong_printer.status_code == 404

    failed = qr_env.client.post(
        "/printers/report_print_result",
        json={
            "device_token": qr_env.printer_token,
            "print_request_id": other_id,
            "status": "FAILED",
            "message": "Paper jam",
        },
    )
    assert failed.status_code == 200
    assert failed.json()["print_request_status"] == "CANCELLED"
    assert failed.json()["job_status"] == "FAILED"
    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, other_id)
        assert record is not None
        assert record.status == PrintRequestStatus.CANCELLED
        job = session.exec(
            select(Print_Jobs).where(Print_Jobs.print_request_id == other_id)
        ).one()
        assert job.status == PrintJobStatus.FAILED
        assert job.message == "Paper jam"
        # A failed print does not silently refund the charged user yet.
        user = session.get(Users, qr_env.user1_id)
        assert user is not None
        assert user.credits_centavos == 2000


def test_wait_for_claim_handles_timeout_claim_and_expiry(qr_env, monkeypatch):
    monkeypatch.setattr(
        print_request_routes,
        "LONG_POLL_POLL_INTERVAL_SECONDS",
        0.01,
    )
    client = qr_env.client

    uploaded = _upload_png(qr_env, (255, 255, 255))
    request_id = uploaded["id"]
    generated = client.post(f"/print-requests/generate_qr/{request_id}")
    assert generated.status_code == 200

    timed_out = client.get(
        f"/print-requests/wait_for_claim/{request_id}?timeout_seconds=0"
    )
    assert timed_out.status_code == 200
    timeout_body = timed_out.json()
    assert timeout_body["status"] == PrintRequestStatus.READY.value
    assert timeout_body["claimed"] is False
    assert timeout_body["expired"] is False
    assert timeout_body["timed_out"] is True
    assert timeout_body["claimed_by_printer_id"] is None

    claimed_at = datetime.now(UTC)
    background_errors: list[BaseException] = []

    def mark_claimed() -> None:
        time.sleep(0.15)
        try:
            with Session(qr_env.engine) as session:
                record = session.get(Print_Requests, request_id)
                assert record is not None
                record.status = PrintRequestStatus.PRINTING
                record.qr_claimed_at = claimed_at
                record.qr_used_at = claimed_at
                session.add(record)
                session.commit()
        except BaseException as exc:  # pragma: no cover - surfaced below
            background_errors.append(exc)

    updater = threading.Thread(target=mark_claimed)
    updater.start()
    started = time.monotonic()
    claimed = client.get(
        f"/print-requests/wait_for_claim/{request_id}?timeout_seconds=3"
    )
    elapsed = time.monotonic() - started
    updater.join(timeout=2)

    assert background_errors == []
    assert claimed.status_code == 200
    claimed_body = claimed.json()
    assert claimed_body["status"] == PrintRequestStatus.PRINTING.value
    assert claimed_body["claimed"] is True
    assert claimed_body["expired"] is False
    assert claimed_body["timed_out"] is False
    assert claimed_body["qr_claimed_at"] is not None
    assert elapsed < 2.0

    second_upload = _upload_png(qr_env, (0, 0, 0))
    second_request_id = second_upload["id"]
    assert second_request_id != request_id
    second_generated = client.post(
        f"/print-requests/generate_qr/{second_request_id}"
    )
    assert second_generated.status_code == 200

    _expire_qr(qr_env, second_request_id)

    started = time.monotonic()
    expired = client.get(
        f"/print-requests/wait_for_claim/{second_request_id}?timeout_seconds=3"
    )
    elapsed = time.monotonic() - started
    assert expired.status_code == 200
    expired_body = expired.json()
    assert expired_body["status"] == PrintRequestStatus.DRAFT.value
    assert expired_body["claimed"] is False
    assert expired_body["expired"] is True
    assert expired_body["timed_out"] is False
    assert elapsed < 1.0
    assert expired_body["qr_expires_at"] is None

    with Session(qr_env.engine) as session:
        record = session.get(Print_Requests, second_request_id)
        assert record is not None
        assert record.status == PrintRequestStatus.DRAFT
        assert record.qr_token_hash is None
        assert record.qr_expires_at is None
