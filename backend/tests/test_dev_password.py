from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import src.models  # noqa: F401
from src.models.printers import Printers
from src.models.users import Users
from src.modules.auth.passwords import verify_password
from src.modules.printer_auth import hash_device_token
from src.config import MAX_FILE_SIZE_BYTES
from src.routes import dev as dev_routes
from src.routes.dev import router as dev_router
from src.sql import dev as dev_sql


def test_dev_password_route_sets_password_for_oauth_user(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    monkeypatch.setattr(dev_sql, "engine", engine)
    monkeypatch.setattr(dev_routes, "IS_DEVELOPMENT", True)

    with Session(engine) as session:
        user = Users(
            email="oauth@example.com",
            password_hash=None,
            oauth_provider="google",
            oauth_id="google-user-1",
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        user_id = user.id

    app = FastAPI()
    app.include_router(dev_router, prefix="/dev")
    client = TestClient(app)

    response = client.post(
        f"/dev/change_user_password/{user_id}",
        json={"new_password": "new-password-123"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "user_id": user_id,
        "email": "oauth@example.com",
        "message": "Password updated",
    }

    with Session(engine) as session:
        user = session.get(Users, user_id)
        assert user is not None
        assert verify_password("new-password-123", user.password_hash)
        assert not verify_password("wrong-password", user.password_hash)
        assert user.oauth_provider == "google"

    short = client.post(
        f"/dev/change_user_password/{user_id}",
        json={"new_password": "short"},
    )
    assert short.status_code == 422

    missing = client.post(
        "/dev/change_user_password/9999",
        json={"new_password": "new-password-123"},
    )
    assert missing.status_code == 404

    monkeypatch.setattr(dev_routes, "IS_DEVELOPMENT", False)
    hidden = client.post(
        f"/dev/change_user_password/{user_id}",
        json={"new_password": "another-password-123"},
    )
    assert hidden.status_code == 404


def test_dev_printer_routes_read_and_rotate_device_token(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    monkeypatch.setattr(dev_sql, "engine", engine)
    monkeypatch.setattr(dev_routes, "IS_DEVELOPMENT", True)

    app = FastAPI()
    app.include_router(dev_router, prefix="/dev")
    client = TestClient(app)
    response = client.post(
        "/dev/create_printer",
        json={
            "name": "Test Kiosk",
            "cups_printer_name": "Test_Printer",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["printer_id"] > 0
    assert body["device_token"]
    with Session(engine) as session:
        printer = session.get(Printers, body["printer_id"])
        assert printer is not None
        assert printer.device_token == body["device_token"]
        assert printer.device_token_hash == hash_device_token(body["device_token"])
        assert printer.device_token_hash != body["device_token"]

    listed = client.get("/dev/list_printers")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["device_token"] == body["device_token"]
    assert "device_token_hash" not in listed.json()[0]

    read = client.get(f"/dev/get_printer/{body['printer_id']}")
    assert read.status_code == 200
    assert read.json()["name"] == "Test Kiosk"
    assert read.json()["device_token"] == body["device_token"]
    assert "device_token_hash" not in read.json()

    updated = client.patch(
        f"/dev/update_printer/{body['printer_id']}",
        json={"name": "Updated Kiosk", "model": "Model X"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated Kiosk"
    assert updated.json()["model"] == "Model X"
    assert updated.json()["device_token"] == body["device_token"]

    rotated = client.post(
        f"/dev/rotate_printer_device_token/{body['printer_id']}"
    )
    assert rotated.status_code == 200
    rotated_token = rotated.json()["device_token"]
    assert rotated_token != body["device_token"]
    with Session(engine) as session:
        printer = session.get(Printers, body["printer_id"])
        assert printer is not None
        assert printer.device_token == rotated_token
        assert printer.device_token_hash == hash_device_token(rotated_token)
        assert printer.device_token_hash != hash_device_token(body["device_token"])
    reread = client.get(f"/dev/get_printer/{body['printer_id']}")
    assert reread.status_code == 200
    assert reread.json()["device_token"] == rotated_token
    assert "device_token_hash" not in reread.json()

    deleted = client.delete(f"/dev/delete_printer/{body['printer_id']}")
    assert deleted.status_code == 200
    assert deleted.json() == {"message": "Printer deactivated"}
    with Session(engine) as session:
        printer = session.get(Printers, body["printer_id"])
        assert printer is not None
        assert not printer.is_active
        assert printer.status.value == "DISABLED"

    monkeypatch.setattr(dev_routes, "IS_DEVELOPMENT", False)
    hidden = client.post(
        "/dev/create_printer",
        json={
            "name": "Hidden Kiosk",
            "cups_printer_name": "Hidden_Printer",
        },
    )
    assert hidden.status_code == 404
    hidden_read = client.get(f"/dev/get_printer/{body['printer_id']}")
    assert hidden_read.status_code == 404


def test_dev_preview_pricing_enforces_file_size_limit(monkeypatch):
    monkeypatch.setattr(dev_routes, "IS_DEVELOPMENT", True)
    app = FastAPI()
    app.include_router(dev_router, prefix="/dev")
    client = TestClient(app)

    response = client.post(
        "/dev/preview_pricing",
        files={
            "file": (
                "too-large.png",
                b"x" * (MAX_FILE_SIZE_BYTES + 1),
                "image/png",
            )
        },
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "File size limit is 10 MiB."
