from __future__ import annotations

import asyncio
import logging
from typing import Literal

from ..api import APIError, ClaimedPrintRequest, api
from ..printer import Printer
from ..printer.archive import (
    PrintArchive,
    build_print_options,
    extract_print_archive,
)
from ..runtime import Capability, Event, Kiosk, State

logger = logging.getLogger(__name__)

_printer = Printer()


def register(app: Kiosk) -> None:
    @app.on("print.requested", state=State.PRINTING, capability=Capability.PRINT)
    async def print_request(event: Event) -> None:
        claim = event.payload
        if not isinstance(claim, ClaimedPrintRequest):
            logger.error(
                "Ignoring print.requested with invalid payload type: %s",
                type(claim).__name__,
            )
            return

        job_ids: list[str] = []
        failure: str | None = None
        archive: PrintArchive | None = None

        try:
            archive = await asyncio.to_thread(extract_print_archive, claim.zip_bytes)
            logger.info(
                "Print request %s: extracted %d file(s) to %s",
                claim.print_request_id,
                len(archive.files),
                archive.temp_dir,
            )

            for item in archive.files:
                options = build_print_options(item)
                logger.info(
                    "Printing %s (%s copies, color=%s, options=%s)",
                    item.archive_path,
                    item.copies,
                    item.color_mode or "queue default",
                    options,
                )
                job = await _printer.print_document(
                    item.path,
                    copies=item.copies,
                    options=options,
                )
                job_ids.append(str(job.job_id))
                logger.info(
                    "Finished printing %s (CUPS job %s)",
                    item.archive_path,
                    job.job_id,
                )
        except Exception as exc:
            failure = str(exc) or type(exc).__name__
            logger.error(
                "Printing request %s failed: %s",
                claim.print_request_id,
                failure,
            )
        else:
            logger.info(
                "Print request %s printed successfully",
                claim.print_request_id,
            )
        finally:
            if archive is not None:
                await asyncio.to_thread(archive.cleanup)
                logger.info(
                    "Deleted temporary files for print request %s",
                    claim.print_request_id,
                )

        reported = await _report_result(claim, job_ids, failure)
        if failure:
            logger.error(
                "Print request %s failed; manual intervention required",
                claim.print_request_id,
            )
            await app.transition(State.ERROR)
        elif reported:
            await app.transition(State.SCANNING)
        else:
            logger.error(
                "Print request %s printed, but its result was not reported; "
                "manual intervention required",
                claim.print_request_id,
            )
            await app.transition(State.ERROR)


async def _report_result(
    claim: ClaimedPrintRequest,
    job_ids: list[str],
    failure: str | None,
) -> bool:
    status: Literal["COMPLETED", "FAILED"] = "FAILED" if failure else "COMPLETED"
    cups_job_id = ",".join(job_ids) or None
    if cups_job_id is not None:
        cups_job_id = cups_job_id[:100]
    message = failure[:2000] if failure else None

    try:
        result = await api.report_print_result(
            claim.print_request_id,
            status,
            cups_job_id=cups_job_id,
            message=message,
        )
    except APIError as exc:
        logger.error(
            "Could not report %s for print request %s: %s",
            status,
            claim.print_request_id,
            exc.detail,
        )
        return False

    logger.info(
        "Reported print request %s as %s (server request=%s, job=%s)",
        result.print_request_id,
        status,
        result.print_request_status,
        result.job_status,
    )
    return True
