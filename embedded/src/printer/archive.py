from __future__ import annotations

import hashlib
import json
import logging
import shutil
import tempfile
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import Any
from zipfile import BadZipFile, ZipFile

logger = logging.getLogger(__name__)

_PRINTER_OPTIONS_PATH = (
    Path(__file__).resolve().parents[2]
    / "printer_docs"
    / "e3470"
    / "options.json"
)


class ArchiveError(RuntimeError):
    """Invalid or unreadable print archive."""


@dataclass(frozen=True)
class PrintArchiveFile:
    file_id: int | None
    path: Path
    archive_path: str
    original_filename: str
    copies: int
    color_mode: str
    paper_size_name: str
    paper_width_in: str
    paper_height_in: str


@dataclass(frozen=True)
class PrintArchive:
    temp_dir: Path
    files: tuple[PrintArchiveFile, ...]

    def cleanup(self) -> None:
        try:
            shutil.rmtree(self.temp_dir)
        except FileNotFoundError:
            return
        except OSError as exc:
            logger.warning(
                "Could not remove temporary print directory %s: %s",
                self.temp_dir,
                exc,
            )


@lru_cache(maxsize=1)
def _printer_options() -> dict[str, Any]:
    try:
        with _PRINTER_OPTIONS_PATH.open(encoding="utf-8") as handle:
            options = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise ArchiveError(f"Could not load printer options: {exc}") from exc
    if not isinstance(options, dict):
        raise ArchiveError("Printer options file must contain a JSON object")
    return options


def _archive_member_path(raw_path: Any) -> PurePosixPath:
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ArchiveError("Print archive manifest has an invalid file path")
    if "\\" in raw_path:
        raise ArchiveError(f"Unsafe archive path: {raw_path!r}")

    path = PurePosixPath(raw_path)
    if (
        path.is_absolute()
        or ".." in path.parts
        or len(path.parts) < 2
        or path.parts[0] != "files"
    ):
        raise ArchiveError(f"Unsafe archive path: {raw_path!r}")
    if path.as_posix() != raw_path:
        raise ArchiveError(f"Non-normalized archive path: {raw_path!r}")
    return path


def _parse_copies(raw: Any, archive_path: str) -> int:
    try:
        copies = int(raw)
    except (TypeError, ValueError) as exc:
        raise ArchiveError(f"Invalid copies for {archive_path}") from exc
    if copies < 1:
        raise ArchiveError(f"Invalid copies for {archive_path}")
    return copies


def _parse_optional_id(raw: Any) -> int | None:
    try:
        return int(raw) if raw is not None else None
    except (TypeError, ValueError):
        return None


def extract_print_archive(zip_bytes: bytes) -> PrintArchive:
    """Validate and extract a claim ZIP into a fresh temporary directory."""
    if not zip_bytes:
        raise ArchiveError("Print archive is empty")

    temp_dir = Path(tempfile.mkdtemp(prefix="inkognito-print-"))
    root = temp_dir.resolve()
    files: list[PrintArchiveFile] = []

    try:
        with ZipFile(BytesIO(zip_bytes)) as archive:
            try:
                manifest_bytes = archive.read("manifest.json")
            except KeyError as exc:
                raise ArchiveError(
                    "Print archive is missing manifest.json"
                ) from exc
            try:
                manifest = json.loads(manifest_bytes.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ArchiveError("Print archive manifest is invalid JSON") from exc
            if not isinstance(manifest, dict):
                raise ArchiveError("Print archive manifest must be a JSON object")

            raw_files = manifest.get("files")
            if not isinstance(raw_files, list) or not raw_files:
                raise ArchiveError("Print archive manifest has no files")

            seen_paths: set[str] = set()
            for raw_file in raw_files:
                if not isinstance(raw_file, dict):
                    raise ArchiveError("Print archive manifest file entry is invalid")

                archive_path = raw_file.get("archive_path")
                member_path = _archive_member_path(archive_path)
                member_posix = member_path.as_posix()
                if member_posix in seen_paths:
                    raise ArchiveError(f"Duplicate archive entry: {member_posix}")
                seen_paths.add(member_posix)

                target = (root / Path(*member_path.parts)).resolve()
                if not target.is_relative_to(root):
                    raise ArchiveError(f"Unsafe archive path: {member_posix}")

                try:
                    file_bytes = archive.read(member_posix)
                except KeyError as exc:
                    raise ArchiveError(
                        f"Print archive is missing {member_posix}"
                    ) from exc

                expected_hash = raw_file.get("sha256")
                if not isinstance(expected_hash, str) or not expected_hash.strip():
                    raise ArchiveError(f"Missing checksum for {member_posix}")
                actual_hash = hashlib.sha256(file_bytes).hexdigest()
                if actual_hash.lower() != expected_hash.strip().lower():
                    raise ArchiveError(f"Checksum mismatch for {member_posix}")

                copies = _parse_copies(raw_file.get("copies", 1), member_posix)
                paper_raw = raw_file.get("paper_size")
                paper = paper_raw if isinstance(paper_raw, dict) else {}
                original_name = raw_file.get("original_filename")
                if not isinstance(original_name, str) or not original_name.strip():
                    original_name = member_path.name

                try:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(file_bytes)
                except OSError as exc:
                    raise ArchiveError(
                        f"Could not extract {member_posix}: {exc}"
                    ) from exc

                files.append(
                    PrintArchiveFile(
                        file_id=_parse_optional_id(raw_file.get("file_id")),
                        path=target,
                        archive_path=member_posix,
                        original_filename=original_name,
                        copies=copies,
                        color_mode=str(raw_file.get("color_mode") or "").upper(),
                        paper_size_name=str(paper.get("name") or ""),
                        paper_width_in=str(paper.get("width_in") or ""),
                        paper_height_in=str(paper.get("height_in") or ""),
                    )
                )
    except ArchiveError:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise
    except (BadZipFile, OSError, ValueError) as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise ArchiveError(f"Invalid print archive: {exc}") from exc
    except Exception:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise

    return PrintArchive(temp_dir=temp_dir, files=tuple(files))


def _custom_page_size(width_in: str, height_in: str) -> str | None:
    try:
        width = Decimal(width_in.strip())
        height = Decimal(height_in.strip())
    except (AttributeError, InvalidOperation):
        return None
    if width <= 0 or height <= 0:
        return None

    options = _printer_options()
    template = str(
        options.get("custom_page_size_template", "Custom.{width}x{height}in")
    )
    try:
        return template.format(
            width=format(width.normalize(), "f"),
            height=format(height.normalize(), "f"),
        )
    except (KeyError, ValueError) as exc:
        raise ArchiveError(f"Invalid custom page size template: {exc}") from exc


def build_print_options(file: PrintArchiveFile) -> dict[str, str]:
    """Map manifest file settings to the configured Canon CUPS options."""
    options = _printer_options()
    cups_options: dict[str, str] = {}

    fit_to_page = options.get("fit_to_page", "true")
    if fit_to_page:
        cups_options["fit-to-page"] = str(fit_to_page)

    page_size = _custom_page_size(file.paper_width_in, file.paper_height_in)
    if page_size is None:
        logger.warning(
            "Paper size width/height is missing or invalid for %s "
            "(width=%r, height=%r); using queue default with fit-to-page",
            file.archive_path,
            file.paper_width_in,
            file.paper_height_in,
        )
    else:
        paper_option = str(options.get("paper_size_option", "PageSize"))
        cups_options[paper_option] = page_size

    color_values = options.get("color_values")
    color_value = (
        color_values.get(file.color_mode)
        if isinstance(color_values, dict)
        else None
    )
    if color_value:
        color_option = str(options.get("color_option", "ColorModel"))
        cups_options[color_option] = str(color_value)
    else:
        logger.warning(
            "Unknown color mode %r for %s; using queue default",
            file.color_mode,
            file.archive_path,
        )

    quality_option = options.get("quality_option")
    quality_value = options.get("quality_value")
    if quality_option and quality_value:
        cups_options[str(quality_option)] = str(quality_value)

    return cups_options
