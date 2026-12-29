from datetime import datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pymupdf
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select
from starlette.middleware.body_limit import RequestBodyLimitMiddleware

import src.models  # noqa: F401
from src.config import MAX_FILE_SIZE_BYTES, MAX_REQUEST_BODY_SIZE_BYTES
from src.database import get_session
from src.models.enums import (
    ColorMode,
    FileStatus,
    FileType,
    PrintRequestStatus,
    UserRole,
)
from src.models.file_records import File_Records
from src.models.paper_sizes import Paper_Sizes
from src.models.print_prices import Print_Prices
from src.models.print_requests import Print_Requests
from src.models.users import Users
from src.modules import storage
from src.modules.auth.dependencies import require_registered_user
from src.routes import print_requests as print_request_routes
from src.routes.paper_sizes import router as paper_sizes_router
from src.routes.print_requests import router as print_requests_router


def _png_bytes(color: tuple[int, int, int], size: tuple[int, int] = (10, 10)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return buffer.getvalue()


def _pdf_bytes(page_count: int = 2) -> bytes:
    document = pymupdf.open()
    try:
        for _ in range(page_count):
            document.new_page(width=612, height=792)
        return document.tobytes()
    finally:
        document.close()


@pytest.fixture
def cart_env(tmp_path, monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    monkeypatch.setattr(storage, "STORAGE_DIR", tmp_path)

    with Session(engine) as session:
        user1 = Users(email="one@example.com", role=UserRole.USER)
        user2 = Users(email="two@example.com", role=UserRole.USER)
        letter = Paper_Sizes(
            name="US Letter",
            price_increase_centavos=100,
            width_in=Decimal("8.50"),
            height_in=Decimal("11.00"),
            is_active=True,
        )
        a4 = Paper_Sizes(
            name="A4",
            price_increase_centavos=0,
            width_in=Decimal("8.27"),
            height_in=Decimal("11.69"),
            is_active=False,
        )
        session.add_all([user1, user2, letter, a4])
        session.flush()

        session.add_all(
            [
                Print_Prices(
                    color_mode=ColorMode.BLACK_AND_WHITE,
                    min_coverage=Decimal("0"),
                    max_coverage=Decimal("50"),
                    price_per_page_centavos=500,
                    is_active=True,
                ),
                Print_Prices(
                    color_mode=ColorMode.BLACK_AND_WHITE,
                    min_coverage=Decimal("50"),
                    max_coverage=None,
                    price_per_page_centavos=1000,
                    is_active=True,
                ),
                Print_Prices(
                    color_mode=ColorMode.COLOR,
                    min_coverage=Decimal("0"),
                    max_coverage=Decimal("50"),
                    price_per_page_centavos=1500,
                    is_active=True,
                ),
                Print_Prices(
                    color_mode=ColorMode.COLOR,
                    min_coverage=Decimal("50"),
                    max_coverage=None,
                    price_per_page_centavos=3000,
                    is_active=True,
                ),
            ]
        )
        session.commit()
        ids = SimpleNamespace(
            engine=engine,
            user1_id=user1.id,
            user2_id=user2.id,
            paper_id=letter.id,
            inactive_paper_id=a4.id,
            storage_dir=tmp_path,
        )

    state = {"user_id": ids.user1_id}
    app = FastAPI()
    app.add_middleware(
        RequestBodyLimitMiddleware,
        max_body_size=MAX_REQUEST_BODY_SIZE_BYTES,
    )
    app.include_router(print_requests_router)
    app.include_router(paper_sizes_router)

    def override_get_session():
        with Session(engine) as session:
            yield session

    def override_user():
        return Users(
            id=state["user_id"],
            email="test@example.com",
            role=UserRole.USER,
        )

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[require_registered_user] = override_user

    ids.app = app
    ids.client = TestClient(app)
    ids.state = state
    return ids


def test_public_paper_sizes_only_lists_active(cart_env):
    response = cart_env.client.get("/paper_sizes")

    assert response.status_code == 200
    assert [item["name"] for item in response.json()] == ["US Letter"]


def test_upload_cart_update_delete_flow(cart_env):
    client = cart_env.client
    paper_id = cart_env.paper_id

    black_png = _png_bytes((0, 0, 0))
    uploaded = client.post(
        "/print-requests/upload_file",
        files={"file": ("black.png", black_png, "image/png")},
        data={
            "paper_size_id": str(paper_id),
            "color_mode": "BLACK_AND_WHITE",
            "copies": "2",
        },
    )
    assert uploaded.status_code == 201
    body = uploaded.json()
    request_id = body["id"]
    assert body["status"] == "DRAFT"
    assert body["total_cost_centavos"] == 2200  # (1000 + 100) * 2
    assert body["total_file_size_bytes"] == len(black_png)
    assert len(body["files"]) == 1
    first_file = body["files"][0]
    assert first_file["original_filename"] == "black.png"
    assert first_file["file_type"] == FileType.IMAGE.value
    assert first_file["mime_type"] == "image/png"
    assert first_file["file_size"] == len(black_png)
    assert first_file["page_count"] == 1
    assert first_file["copies"] == 2
    assert first_file["color_mode"] == "BLACK_AND_WHITE"
    assert first_file["subtotal_cost_centavos"] == 2200
    assert "file_path" not in first_file
    file_id = first_file["id"]

    with Session(cart_env.engine) as session:
        record = session.get(File_Records, file_id)
        assert record is not None
        assert record.file_path is not None
        stored_path = cart_env.storage_dir / record.file_path
        assert stored_path.read_bytes() == black_png
        assert record.status == FileStatus.AVAILABLE

    white_png = _png_bytes((255, 255, 255))
    second = client.post(
        "/print-requests/upload_file",
        files={"file": ("white.png", white_png, "image/png")},
        data={
            "print_request_id": str(request_id),
            "paper_size_id": str(paper_id),
            "color_mode": "COLOR",
        },
    )
    assert second.status_code == 201
    assert second.json()["total_cost_centavos"] == 3800  # 2200 + (1500 + 100)
    assert second.json()["total_file_size_bytes"] == len(black_png) + len(white_png)

    updated = client.patch(
        f"/print-requests/update_print_request_file/{request_id}/{file_id}",
        json={"copies": 3},
    )
    assert updated.status_code == 200
    assert updated.json()["files"][0]["copies"] == 3
    assert updated.json()["files"][0]["subtotal_cost_centavos"] == 3300
    assert updated.json()["total_cost_centavos"] == 4900

    recolored = client.patch(
        f"/print-requests/update_print_request_file/{request_id}/{file_id}",
        json={"copies": 2, "color_mode": "COLOR"},
    )
    assert recolored.status_code == 200
    # RGB black becomes 75% CMYK coverage -> 3000 + 100 per page, 2 copies.
    assert recolored.json()["files"][0]["subtotal_cost_centavos"] == 6200
    assert recolored.json()["total_cost_centavos"] == 7800

    invalid_paper = client.patch(
        f"/print-requests/update_print_request_file/{request_id}/{file_id}",
        json={"paper_size_id": cart_env.inactive_paper_id},
    )
    assert invalid_paper.status_code == 422
    assert invalid_paper.json()["detail"] == "Paper size is not active"

    null_field = client.patch(
        f"/print-requests/update_print_request_file/{request_id}/{file_id}",
        json={"copies": None},
    )
    assert null_field.status_code == 422

    deleted = client.delete(f"/print-requests/delete_print_request_file/{request_id}/{file_id}")
    assert deleted.status_code == 200
    assert len(deleted.json()["files"]) == 1
    assert deleted.json()["files"][0]["original_filename"] == "white.png"
    assert deleted.json()["total_cost_centavos"] == 1600
    assert deleted.json()["total_file_size_bytes"] == len(white_png)
    assert not stored_path.exists()

    with Session(cart_env.engine) as session:
        record = session.get(File_Records, file_id)
        assert record is not None
        assert record.status == FileStatus.DELETED
        assert record.deleted_at is not None
        print_request = session.get(Print_Requests, request_id)
        assert print_request is not None
        assert print_request.total_cost_centavos == 1600

    got = client.get(f"/print-requests/get_print_request/{request_id}")
    assert got.status_code == 200
    assert got.json()["total_cost_centavos"] == 1600

    deleted_again = client.delete(f"/print-requests/delete_print_request_file/{request_id}/{file_id}")
    assert deleted_again.status_code == 404


def test_upload_can_create_draft_and_append_in_one_request(cart_env):
    client = cart_env.client

    first = client.post(
        "/print-requests/upload_file",
        files={"file": ("white.png", _png_bytes((255, 255, 255)), "image/png")},
    )
    assert first.status_code == 201
    first_body = first.json()
    assert first_body["status"] == "DRAFT"
    assert first_body["total_cost_centavos"] == 1600  # default COLOR + active paper
    assert len(first_body["files"]) == 1
    assert first_body["files"][0]["original_filename"] == "white.png"
    request_id = first_body["id"]

    second = client.post(
        "/print-requests/upload_file",
        files={"file": ("black.png", _png_bytes((0, 0, 0)), "image/png")},
        data={
            "print_request_id": str(request_id),
            "color_mode": "BLACK_AND_WHITE",
        },
    )
    assert second.status_code == 201
    second_body = second.json()
    assert second_body["id"] == request_id
    assert second_body["total_cost_centavos"] == 2700  # 1600 + (1000 + 100)
    assert [item["original_filename"] for item in second_body["files"]] == [
        "white.png",
        "black.png",
    ]

    failed = client.post(
        "/print-requests/upload_file",
        files={"file": ("bad.png", b"not an image", "image/png")},
    )
    assert failed.status_code == 400

    listed = client.get("/print-requests/list_print_requests")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["id"] == request_id

    with Session(cart_env.engine) as session:
        assert len(session.exec(select(Print_Requests)).all()) == 1
        assert len(session.exec(select(File_Records)).all()) == 2


def test_upload_enforces_per_file_size_limit(cart_env):
    client = cart_env.client

    at_limit = client.post(
        "/print-requests/upload_file",
        files={
            "file": (
                "at-limit.png",
                b"x" * MAX_FILE_SIZE_BYTES,
                "image/png",
            )
        },
    )
    # Multipart overhead is allowed through the request-body limit, and the
    # exact per-file limit reaches file validation rather than being rejected.
    assert at_limit.status_code == 400

    over_limit = client.post(
        "/print-requests/upload_file",
        files={
            "file": (
                "too-large.png",
                b"x" * (MAX_FILE_SIZE_BYTES + 1),
                "image/png",
            )
        },
    )
    assert over_limit.status_code == 413
    assert over_limit.json()["detail"] == "File size limit is 10 MiB."

    with Session(cart_env.engine) as session:
        assert session.exec(select(Print_Requests)).all() == []
        assert session.exec(select(File_Records)).all() == []
    assert list(cart_env.storage_dir.iterdir()) == []


def test_upload_rejects_file_that_would_exceed_request_size_limit(
    cart_env,
    monkeypatch,
):
    first_bytes = _png_bytes((255, 255, 255))
    next_bytes = _png_bytes((0, 0, 0))
    monkeypatch.setattr(
        print_request_routes,
        "MAX_PRINT_REQUEST_SIZE_BYTES",
        len(first_bytes) + len(next_bytes) - 1,
    )

    first = cart_env.client.post(
        "/print-requests/upload_file",
        files={"file": ("white.png", first_bytes, "image/png")},
        data={"paper_size_id": str(cart_env.paper_id), "color_mode": "COLOR"},
    )
    assert first.status_code == 201
    request_id = first.json()["id"]

    rejected = cart_env.client.post(
        "/print-requests/upload_file",
        files={"file": ("black.png", next_bytes, "image/png")},
        data={
            "print_request_id": str(request_id),
            "paper_size_id": str(cart_env.paper_id),
            "color_mode": "COLOR",
        },
    )
    assert rejected.status_code == 413
    assert rejected.json()["detail"].endswith(
        "Delete a file from this request before adding another."
    )

    current = cart_env.client.get(
        f"/print-requests/get_print_request/{request_id}"
    )
    assert current.status_code == 200
    assert len(current.json()["files"]) == 1
    assert current.json()["total_file_size_bytes"] == len(first_bytes)
    with Session(cart_env.engine) as session:
        records = session.exec(select(File_Records)).all()
        assert len(records) == 1


def test_upload_reuses_single_draft_and_allows_duplicate_filenames(cart_env):
    client = cart_env.client

    first = client.post(
        "/print-requests/upload_file",
        files={"file": ("same.png", _png_bytes((255, 255, 255)), "image/png")},
    )
    assert first.status_code == 201
    first_body = first.json()
    request_id = first_body["id"]

    second = client.post(
        "/print-requests/upload_file",
        files={"file": ("same.png", _png_bytes((0, 0, 0)), "image/png")},
    )
    assert second.status_code == 201
    second_body = second.json()
    assert second_body["id"] == request_id

    third = client.post(
        "/print-requests/upload_file",
        files={"file": ("same.png", _png_bytes((128, 128, 128)), "image/png")},
    )
    assert third.status_code == 201
    third_body = third.json()
    assert third_body["id"] == request_id
    assert [item["original_filename"] for item in third_body["files"]] == [
        "same.png",
        "same.png",
        "same.png",
    ]

    with Session(cart_env.engine) as session:
        assert len(session.exec(select(Print_Requests)).all()) == 1
        records = session.exec(select(File_Records).order_by(File_Records.id)).all()  # type: ignore[arg-type]
        assert len(records) == 3
        paths = [record.file_path for record in records]
        assert all(paths)
        assert len(set(paths)) == 3
        assert all((cart_env.storage_dir / path).is_file() for path in paths if path)


def test_duplicate_file_content_is_rejected_unless_disabled(cart_env, monkeypatch):
    client = cart_env.client
    black_png = _png_bytes((0, 0, 0))

    first = client.post(
        "/print-requests/upload_file",
        files={"file": ("first.png", black_png, "image/png")},
    )
    assert first.status_code == 201
    first_body = first.json()
    request_id = first_body["id"]
    original_total = first_body["total_cost_centavos"]

    duplicate = client.post(
        "/print-requests/upload_file",
        files={"file": ("second.png", black_png, "image/png")},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == (
        "An identical file is already in this print request"
    )

    with Session(cart_env.engine) as session:
        assert len(session.exec(select(Print_Requests)).all()) == 1
        assert len(session.exec(select(File_Records)).all()) == 1
        print_request = session.get(Print_Requests, request_id)
        assert print_request is not None
        assert print_request.total_cost_centavos == original_total
    assert len([path for path in cart_env.storage_dir.rglob("*") if path.is_file()]) == 1

    monkeypatch.setattr(print_request_routes, "CHECK_FOR_DUPLICATE_FILES", False)
    allowed = client.post(
        "/print-requests/upload_file",
        files={"file": ("third.png", black_png, "image/png")},
    )
    assert allowed.status_code == 201
    allowed_body = allowed.json()
    assert allowed_body["id"] == request_id
    assert len(allowed_body["files"]) == 2
    assert allowed_body["total_cost_centavos"] == original_total * 2
    assert len([path for path in cart_env.storage_dir.rglob("*") if path.is_file()]) == 2


def test_upload_pdf_and_keep_its_metadata(cart_env):
    client = cart_env.client
    pdf = _pdf_bytes(page_count=2)

    response = client.post(
        "/print-requests/upload_file",
        files={"file": ("pages.pdf", pdf, "application/pdf")},
        data={
            "paper_size_id": str(cart_env.paper_id),
            "color_mode": "BLACK_AND_WHITE",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["total_cost_centavos"] == 1200  # (500 + 100) * 2 pages
    file_data = body["files"][0]
    assert file_data["file_type"] == FileType.DOCUMENT.value
    assert file_data["mime_type"] == "application/pdf"
    assert file_data["page_count"] == 2

    with Session(cart_env.engine) as session:
        record = session.get(File_Records, file_data["id"])
        assert record is not None
        assert record.file_path is not None
        assert record.file_path.endswith(".pdf")
        timestamp, uuid_part = Path(record.file_path).stem.split("_", 1)
        datetime.strptime(timestamp, "%Y%m%dT%H%M%SZ")
        assert len(uuid_part) == 32
        assert (cart_env.storage_dir / record.file_path).read_bytes() == pdf


def test_upload_errors_do_not_create_records_or_files(cart_env):
    client = cart_env.client

    empty = client.post(
        "/print-requests/upload_file",
        files={"file": ("empty.png", b"", "image/png")},
        data={"paper_size_id": str(cart_env.paper_id)},
    )
    assert empty.status_code == 400

    corrupt = client.post(
        "/print-requests/upload_file",
        files={"file": ("corrupt.png", b"not an image", "image/png")},
        data={"paper_size_id": str(cart_env.paper_id)},
    )
    assert corrupt.status_code == 400

    gif_buffer = BytesIO()
    Image.new("RGB", (10, 10), (255, 255, 255)).save(gif_buffer, format="GIF")
    unsupported = client.post(
        "/print-requests/upload_file",
        files={"file": ("image.gif", gif_buffer.getvalue(), "image/gif")},
        data={"paper_size_id": str(cart_env.paper_id)},
    )
    assert unsupported.status_code == 400

    missing_paper = client.post(
        "/print-requests/upload_file",
        files={"file": ("white.png", _png_bytes((255, 255, 255)), "image/png")},
        data={"paper_size_id": "9999"},
    )
    assert missing_paper.status_code == 404

    inactive_paper = client.post(
        "/print-requests/upload_file",
        files={"file": ("white.png", _png_bytes((255, 255, 255)), "image/png")},
        data={"paper_size_id": str(cart_env.inactive_paper_id)},
    )
    assert inactive_paper.status_code == 422

    with Session(cart_env.engine) as session:
        assert session.exec(select(Print_Requests)).all() == []
        assert session.exec(select(File_Records)).all() == []
    assert list(cart_env.storage_dir.iterdir()) == []


def test_requests_are_owned_and_locked_after_draft(cart_env):
    client = cart_env.client
    upload = client.post(
        "/print-requests/upload_file",
        files={"file": ("white.png", _png_bytes((255, 255, 255)), "image/png")},
        data={
            "paper_size_id": str(cart_env.paper_id),
            "color_mode": "BLACK_AND_WHITE",
        },
    )
    request_id = upload.json()["id"]
    file_id = upload.json()["files"][0]["id"]

    cart_env.state["user_id"] = cart_env.user2_id
    assert client.get(f"/print-requests/get_print_request/{request_id}").status_code == 404
    assert (
        client.post(
            "/print-requests/upload_file",
            files={"file": ("white.png", _png_bytes((255, 255, 255)), "image/png")},
            data={
                "print_request_id": str(request_id),
                "paper_size_id": str(cart_env.paper_id),
            },
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/print-requests/update_print_request_file/{request_id}/{file_id}",
            json={"copies": 2},
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/print-requests/delete_print_request_file/{request_id}/{file_id}").status_code
        == 404
    )

    cart_env.state["user_id"] = cart_env.user1_id
    with Session(cart_env.engine) as session:
        print_request = session.get(Print_Requests, request_id)
        assert print_request is not None
        print_request.status = PrintRequestStatus.READY
        session.add(print_request)
        session.commit()

    assert (
        client.post(
            "/print-requests/upload_file",
            files={"file": ("white.png", _png_bytes((255, 255, 255)), "image/png")},
            data={
                "print_request_id": str(request_id),
                "paper_size_id": str(cart_env.paper_id),
            },
        ).status_code
        == 409
    )
    assert (
        client.patch(
            f"/print-requests/update_print_request_file/{request_id}/{file_id}",
            json={"copies": 2},
        ).status_code
        == 409
    )
    assert (
        client.delete(f"/print-requests/delete_print_request_file/{request_id}/{file_id}").status_code
        == 409
    )


def test_storage_rejects_paths_outside_storage_root(cart_env, tmp_path):
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("secret")
    try:
        with pytest.raises(storage.StorageError):
            storage.read_file(f"../{outside.name}")
        with pytest.raises(storage.StorageError):
            storage.read_file(str(outside))
    finally:
        outside.unlink(missing_ok=True)
