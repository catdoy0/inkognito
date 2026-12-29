from __future__ import annotations

import asyncio
import logging

from .. import config
from ..api import APIError, api
from ..camera import Camera
from ..printer import Printer
from ..runtime import Event, Kiosk, State

logger = logging.getLogger(__name__)

_camera = Camera()
_printer = Printer()
_printer_online = False


def register(app: Kiosk) -> None:
    @app.on_startup
    async def start_testing() -> None:
        """Move from the initial IDLE state into the startup test state."""
        await app.transition(State.TESTING)

    @app.on_enter(State.TESTING)
    async def enter_testing() -> None:
        await app.emit("testing.check")

    @app.on("testing.check", state=State.TESTING)
    async def run_testing_check(event: Event) -> None:
        failures: list[str] = []

        try:
            await asyncio.to_thread(_camera.check)
        except Exception as exc:
            failures.append(f"camera: {exc}")

        try:
            await asyncio.to_thread(_printer.check)
        except Exception as exc:
            failures.append(f"printer: {exc}")

        if not failures:
            try:
                result = await api.set_printer_status("ONLINE")
            except APIError as exc:
                failures.append(f"server: {exc.detail}")
            else:
                global _printer_online
                _printer_online = True
                logger.info(
                    "Server check passed: printer %s is %s",
                    result.printer_id,
                    result.status,
                )

        if failures:
            logger.error(
                "Startup checks failed: %s; retrying in %.1fs",
                "; ".join(failures),
                config.TEST_RETRY_SECONDS,
            )
            await asyncio.sleep(config.TEST_RETRY_SECONDS)
            if app.state is State.TESTING:
                await app.emit("testing.check")
            return

        logger.info("All startup checks passed")
        await app.transition(State.SCANNING)

    @app.on_shutdown
    async def mark_printer_offline() -> None:
        global _printer_online

        if not _printer_online:
            logger.info("Printer was not marked ONLINE; skipping OFFLINE update")
            return

        try:
            result = await asyncio.wait_for(
                api.set_printer_status("OFFLINE"),
                timeout=5.0,
            )
        except APIError as exc:
            logger.warning("Could not mark printer OFFLINE: %s", exc.detail)
            return
        except TimeoutError:
            logger.warning("Could not mark printer OFFLINE: request timed out")
            return

        _printer_online = False
        logger.info(
            "Printer marked %s (printer_id=%s)",
            result.status,
            result.printer_id,
        )
