import asyncio
import logging
import os

import pytest

from src.printer import JobState, Printer, PrinterError

logging.basicConfig(level=logging.INFO)

RUN_PRINTER_TESTS = os.getenv("RUN_PRINTER_TESTS", "").lower() in {
    "1",
    "true",
    "yes",
}
requires_real_printer = pytest.mark.skipif(
    not RUN_PRINTER_TESTS,
    reason="Set RUN_PRINTER_TESTS=1 to run tests that send jobs to the real printer",
)


def test_printer_initialization():
    printer = Printer()
    try:
        name = printer.printer_name
    except PrinterError as exc:
        pytest.skip(f"Configured CUPS printer is unavailable: {exc}")

    logging.info(
        "Printer initialized with URI: %s and Name: %s",
        printer.device_uri,
        name,
    )
    assert name


@requires_real_printer
def test_printer_print_test_page():
    printer = Printer()
    logging.info(
        "Printer initialized with URI: %s and Name: %s",
        printer.device_uri,
        printer.printer_name,
    )

    job = asyncio.run(printer.print_test_page())
    logging.info("Test page print function executed (job %s).", job.job_id)

    assert job.get_job_state() is JobState.COMPLETED
