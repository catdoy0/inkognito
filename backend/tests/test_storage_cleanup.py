from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

import src.models  # noqa: F401
from src.models.enums import PrintRequestStatus
from src.models.print_requests import Print_Requests
from src.models.users import Users
from src.modules import storage


def test_delete_completed_print_request_uploads(tmp_path, monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    monkeypatch.setattr(storage, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(storage, "engine", engine)

    with Session(engine) as session:
        user = Users(email="cleanup@example.com")
        session.add(user)
        session.commit()
        session.refresh(user)

        completed = Print_Requests(
            user_id=user.id, # type: ignore
            status=PrintRequestStatus.COMPLETED,
        )
        draft = Print_Requests(user_id=user.id, status=PrintRequestStatus.DRAFT) # type: ignore
        session.add_all([completed, draft])
        session.commit()
        session.refresh(completed)
        session.refresh(draft)
        completed_id, draft_id = completed.id, draft.id

    for request_id in (completed_id, draft_id):
        directory = tmp_path / "print_requests" / str(request_id)
        directory.mkdir(parents=True)
        (directory / "upload.pdf").write_bytes(b"content")

    storage.delete_completed_print_request_uploads()

    assert not (tmp_path / "print_requests" / str(completed_id)).exists()
    assert (tmp_path / "print_requests" / str(draft_id) / "upload.pdf").exists()
