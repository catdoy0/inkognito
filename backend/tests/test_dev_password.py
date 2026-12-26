from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import src.models  # noqa: F401
from src.models.users import Users
from src.modules.auth.passwords import verify_password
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
