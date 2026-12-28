from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from .. import config
from .printjob import JobState, PrintJob

logger = logging.getLogger(__name__)


class PrinterError(RuntimeError):
    """CUPS connection, lookup, or print job error."""


class Printer:
    def __init__(self, device_uri: str | None = None):
        self.device_uri = device_uri or config.DEVICE_URI
        self._cups: Any | None = None
        self._conn: Any | None = None
        self.printer: str | None = None

    def _get_cups(self) -> Any:
        if self._cups is None:
            try:
                import cups
            except (ImportError, OSError) as exc:
                raise PrinterError(
                    "CUPS Python bindings are not available"
                ) from exc
            self._cups = cups
        return self._cups

    @property
    def conn(self) -> Any:
        if self._conn is None:
            cups = self._get_cups()
            try:
                self._conn = cups.Connection()
            except Exception as exc:
                raise PrinterError(f"Could not connect to CUPS: {exc}") from exc
        return self._conn

    @property
    def printer_name(self) -> str:
        if self.printer:
            return self.printer
        return self.get_printer()

    def get_printer(self) -> str:
        if not self.device_uri:
            raise PrinterError("PRINTER_DEVICE_URI is not configured")
        try:
            printers = self.conn.getPrinters()
        except PrinterError:
            raise
        except Exception as exc:
            raise PrinterError(f"Could not query CUPS printers: {exc}") from exc
        for name, attributes in printers.items():
            if attributes.get("device-uri") == self.device_uri:
                self.printer = name
                return name
        raise PrinterError(f"Printer with device URI {self.device_uri} not found.")

    def check(self) -> None:
        if config.SKIP_PRINTER:
            logger.info("Printer check skipped (SKIP_PRINTER=true)")
            return
        name = self.get_printer()
        logger.info("Printer check passed: %s", name)

    def start_print_test_page(self) -> PrintJob:
        name = self.printer_name
        cups = self._get_cups()
        try:
            job_id = self.conn.printTestPage(name)
        except cups.IPPError as exc:
            logger.error("Failed to print test page: %s", exc)
            raise PrinterError(f"Failed to print test page: {exc}") from exc
        except Exception as exc:
            raise PrinterError(f"Failed to print test page: {exc}") from exc
        logger.info("Test page sent to printer %s with job ID: %s", name, job_id)
        return PrintJob(self, job_id)

    def start_print_document(
        self,
        file_path: str | Path,
        *,
        copies: int = 1,
        options: dict[str, str] | None = None,
    ) -> PrintJob:
        if copies < 1:
            raise ValueError("copies must be at least 1")
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"The file {file_path} does not exist.")
        name = self.printer_name
        cups = self._get_cups()
        cups_options = dict(options or {})
        cups_options["copies"] = str(copies)
        try:
            job_id = self.conn.printFile(name, str(path), path.name, cups_options)
        except cups.IPPError as exc:
            logger.error("Failed to print document %s: %s", path, exc)
            raise PrinterError(f"Failed to print document {path}: {exc}") from exc
        except Exception as exc:
            raise PrinterError(f"Failed to print document {path}: {exc}") from exc
        logger.info(
            "Document %s sent to printer %s with job ID: %s",
            path,
            name,
            job_id,
        )
        return PrintJob(self, job_id)

    async def _wait_for_job_completion(self, job: PrintJob) -> bool:
        job_state = await asyncio.to_thread(job.get_job_state)

        while job_state not in (
            JobState.COMPLETED,
            JobState.ABORTED,
            JobState.CANCELED,
            JobState.PROCESSING_STOPPED,
        ):
            await asyncio.sleep(1)
            job_state = await asyncio.to_thread(job.get_job_state)
            logger.debug("Job %s state: %s", job.job_id, job_state)

        if job_state == JobState.COMPLETED:
            logger.info("Job %s completed successfully.", job.job_id)
            return True

        logger.error("Job %s failed. State: %s", job.job_id, job_state)
        return False

    async def _job_failure_message(self, job: PrintJob, label: str) -> str:
        state = await asyncio.to_thread(job.get_job_state)
        reasons = await asyncio.to_thread(job.get_job_state_reasons)
        message = await asyncio.to_thread(job.get_job_state_message)
        parts = [f"{label} {job.job_id} failed (state: {state})"]
        if reasons:
            parts.append(f"reasons: {reasons}")
        if message:
            parts.append(f"message: {message}")
        return "; ".join(parts)

    async def print_document(
        self,
        file_path: str | Path,
        *,
        copies: int = 1,
        options: dict[str, str] | None = None,
    ) -> PrintJob:
        job = await asyncio.to_thread(
            self.start_print_document,
            file_path,
            copies=copies,
            options=options,
        )
        if not await self._wait_for_job_completion(job):
            raise PrinterError(
                await self._job_failure_message(job, "Print job")
            )
        return job

    async def print_test_page(self) -> PrintJob:
        job = await asyncio.to_thread(self.start_print_test_page)
        if not await self._wait_for_job_completion(job):
            raise PrinterError(
                await self._job_failure_message(job, "Print test job")
            )
        return job
