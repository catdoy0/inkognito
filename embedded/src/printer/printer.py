from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path
from typing import Any

from .. import config
from .printjob import JobState, PrintJob

logger = logging.getLogger(__name__)

_FATAL_PRINTER_REASONS = frozenset({"other-error", "paused", "shutdown", "stopped"})
_FATAL_JOB_STATE_REASONS = frozenset({"job-stopped"})
_ERROR_CONFIRM_SECONDS = 2.0


class PrinterError(RuntimeError):
    """CUPS connection, lookup, or print job error."""


def _reason_list(value: Any) -> list[str]:
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    try:
        return [str(item) for item in value if item]
    except TypeError:
        return [str(value)]


def _fatal_printer_reasons(value: Any) -> list[str]:
    return [
        reason
        for reason in _reason_list(value)
        if reason.lower() in _FATAL_PRINTER_REASONS
        or reason.lower().endswith("-error")
    ]


def _has_job_stopped(value: Any) -> bool:
    return any(
        reason.lower() in _FATAL_JOB_STATE_REASONS
        for reason in _reason_list(value)
    )


def _completed_with_errors(value: Any) -> bool:
    return any(
        reason.lower() == "job-completed-with-errors"
        for reason in _reason_list(value)
    )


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

    async def _cancel_job(self, job: PrintJob) -> None:
        try:
            await asyncio.to_thread(job.conn.cancelJob, job.job_id)
        except Exception as exc:
            logger.warning("Could not cancel CUPS job %s: %s", job.job_id, exc)
        else:
            logger.info("Canceled CUPS job %s", job.job_id)

    @staticmethod
    def _job_details(
        job: PrintJob,
        *,
        state: JobState | None,
        label: str = "Print job",
        reasons: Any = None,
        printer_reasons: Any = None,
        message: str | None = None,
        sheets: int | None = None,
        headline: str | None = None,
    ) -> str:
        parts = [
            headline or f"{label} {job.job_id} failed (state: {state})"
        ]
        reason_text = ", ".join(_reason_list(reasons))
        if reason_text:
            parts.append(f"reasons: {reason_text}")
        printer_reason_text = ", ".join(_reason_list(printer_reasons))
        if printer_reason_text:
            parts.append(f"printer reasons: {printer_reason_text}")
        if message:
            parts.append(f"message: {message}")
        if sheets is not None:
            parts.append(f"sheets completed: {sheets}")
        return "; ".join(parts)

    async def _wait_for_job_completion(
        self,
        job: PrintJob,
        *,
        label: str = "Print job",
    ) -> None:
        started = time.monotonic()
        timeout = max(0.0, config.PRINT_JOB_TIMEOUT_SECONDS)
        poll_interval = 1.0
        fatal_since: float | None = None

        while True:
            state = await asyncio.to_thread(job.get_job_state)
            reasons = await asyncio.to_thread(job.get_job_state_reasons)
            printer_reasons = await asyncio.to_thread(
                job.get_job_printer_state_reasons
            )
            message = await asyncio.to_thread(
                job.get_job_printer_state_message
            )
            if not message:
                message = await asyncio.to_thread(job.get_job_state_message)
            sheets = await asyncio.to_thread(lambda: job.sheets_completed)

            if state == JobState.COMPLETED:
                if sheets == 0 or _completed_with_errors(reasons):
                    logger.error(
                        "%s %s completed but reported an error",
                        label,
                        job.job_id,
                    )
                    raise PrinterError(
                        self._job_details(
                            job,
                            state=state,
                            label=label,
                            reasons=reasons,
                            printer_reasons=printer_reasons,
                            message=message,
                            sheets=sheets,
                        )
                    )
                logger.info("Job %s completed successfully.", job.job_id)
                return

            if state in (
                JobState.ABORTED,
                JobState.CANCELED,
                JobState.PROCESSING_STOPPED,
            ):
                logger.error("%s %s failed. State: %s", label, job.job_id, state)
                raise PrinterError(
                    self._job_details(
                        job,
                        state=state,
                        label=label,
                        reasons=reasons,
                        printer_reasons=printer_reasons,
                        message=message,
                        sheets=sheets,
                    )
                )

            fatal_reasons = _fatal_printer_reasons(printer_reasons)
            if fatal_reasons or _has_job_stopped(reasons):
                now = time.monotonic()
                fatal_text = ", ".join(fatal_reasons) or ", ".join(
                    _reason_list(reasons)
                )
                if fatal_since is None:
                    fatal_since = now
                    logger.warning(
                        "%s %s reports printer error (%s); confirming for %.1fs",
                        label,
                        job.job_id,
                        fatal_text,
                        _ERROR_CONFIRM_SECONDS,
                    )
                if now - fatal_since >= _ERROR_CONFIRM_SECONDS:
                    logger.error(
                        "%s %s stopped with printer error: %s",
                        label,
                        job.job_id,
                        fatal_text,
                    )
                    await self._cancel_job(job)
                    raise PrinterError(
                        self._job_details(
                            job,
                            state=state,
                            label=label,
                            reasons=reasons,
                            printer_reasons=printer_reasons,
                            message=message,
                            sheets=sheets,
                        )
                    )
            else:
                fatal_since = None

            elapsed = time.monotonic() - started
            if elapsed >= timeout:
                logger.error(
                    "%s %s timed out after %.1fs", label, job.job_id, elapsed
                )
                await self._cancel_job(job)
                raise PrinterError(
                    self._job_details(
                        job,
                        state=state,
                        label=label,
                        reasons=reasons,
                        printer_reasons=printer_reasons,
                        message=message,
                        sheets=sheets,
                        headline=(
                            f"{label} {job.job_id} timed out after "
                            f"{timeout:g}s (state: {state})"
                        ),
                    )
                )

            logger.debug(
                "Job %s state: %s (sheets=%s, printer reasons=%s)",
                job.job_id,
                state,
                sheets,
                printer_reasons,
            )
            await asyncio.sleep(min(poll_interval, timeout - elapsed))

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
        await self._wait_for_job_completion(job)
        return job

    async def print_test_page(self) -> PrintJob:
        job = await asyncio.to_thread(self.start_print_test_page)
        await self._wait_for_job_completion(job, label="Print test job")
        return job
