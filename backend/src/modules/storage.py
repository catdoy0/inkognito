import logging
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, UnidentifiedImageError
from sqlmodel import Session, select

from src.config import FILE_STORAGE_DIR, MAX_IMAGE_PIXELS
from src.database import engine
from src.models.enums import FileType, PrintRequestStatus
from src.models.print_requests import Print_Requests
from src.modules.pricing import InvalidFileError, UnsupportedFileError

STORAGE_DIR = FILE_STORAGE_DIR
logger = logging.getLogger(__name__)


class StorageError(Exception):
    """Raised when a stored upload cannot be read or written."""


@dataclass(frozen=True)
class FileMetadata:
    extension: str
    mime_type: str
    file_type: FileType


def inspect_file_bytes(data: bytes) -> FileMetadata:
    """Identify a supported upload from its bytes rather than its filename."""
    if not data:
        raise InvalidFileError("File is empty")

    if b"%PDF-" in data[:1024]:
        return FileMetadata(
            extension=".pdf",
            mime_type="application/pdf",
            file_type=FileType.DOCUMENT,
        )

    try:
        with Image.open(BytesIO(data)) as image:
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise InvalidFileError(
                    f"Image exceeds the {MAX_IMAGE_PIXELS} pixel limit"
                )
            image_format = image.format
    except InvalidFileError:
        raise
    except Image.DecompressionBombError as exc:
        raise InvalidFileError("Image dimensions are too large") from exc
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise InvalidFileError("Could not read image file") from exc

    if image_format == "PNG":
        return FileMetadata(
            extension=".png",
            mime_type="image/png",
            file_type=FileType.IMAGE,
        )
    if image_format == "JPEG":
        return FileMetadata(
            extension=".jpg",
            mime_type="image/jpeg",
            file_type=FileType.IMAGE,
        )

    raise UnsupportedFileError("Only PDF, PNG, and JPEG files are supported")


def normalize_original_filename(filename: str | None) -> str:
    """Keep a safe display filename without path components or control chars."""
    raw = (filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = "".join(ch for ch in raw if ch.isprintable()).strip()
    if not cleaned or cleaned in {".", ".."}:
        cleaned = "upload"
    return cleaned[:255]


def resolve_stored_path(relative_path: str) -> Path:
    relative = Path(relative_path)
    if relative.is_absolute():
        raise StorageError("Invalid stored file path")

    root = STORAGE_DIR.resolve()
    target = (root / relative).resolve()
    if not target.is_relative_to(root):
        raise StorageError("Invalid stored file path")
    return target


def save_file(print_request_id: int, data: bytes, metadata: FileMetadata) -> str:
    """Write upload bytes under a generated path and return the relative path."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    relative_path = (
        Path("print_requests")
        / str(print_request_id)
        / f"{timestamp}_{uuid4().hex}{metadata.extension}"
    )
    target = resolve_stored_path(relative_path.as_posix())
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    except OSError as exc:
        raise StorageError("Could not save uploaded file") from exc
    return relative_path.as_posix()


def read_file(relative_path: str) -> bytes:
    target = resolve_stored_path(relative_path)
    try:
        return target.read_bytes()
    except OSError as exc:
        raise StorageError("Stored file is unavailable") from exc


def delete_file(relative_path: str) -> None:
    target = resolve_stored_path(relative_path)
    try:
        target.unlink(missing_ok=True)
    except OSError as exc:
        raise StorageError("Could not delete stored file") from exc


def delete_completed_print_request_uploads() -> None:
    """Delete stored uploads for all COMPLETED print requests."""
    with Session(engine) as session:
        request_ids = session.exec(
            select(Print_Requests.id).where(
                Print_Requests.status == PrintRequestStatus.COMPLETED
            )
        ).all()

    for request_id in request_ids:
        if request_id is None:
            continue
        try:
            target = resolve_stored_path(f"print_requests/{request_id}")
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
        except (OSError, StorageError):
            logger.warning(
                "Could not delete uploads for completed print request %s",
                request_id,
            )
