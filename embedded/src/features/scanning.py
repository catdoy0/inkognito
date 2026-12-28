from __future__ import annotations

import asyncio
import logging

from .. import config
from ..camera import Camera, CameraError
from ..runtime import Capability, Event, Kiosk, State

logger = logging.getLogger(__name__)

_camera = Camera()
_camera_ready = False


def register(app: Kiosk) -> None:
    @app.on_enter(State.SCANNING)
    async def enter_scanning() -> None:
        global _camera_ready
        _camera_ready = False
        try:
            await asyncio.to_thread(_camera.open)
        except CameraError as exc:
            logger.error("Could not open camera for scanning: %s", exc)
            await app.emit("scanning.failed", str(exc))
            return
        _camera_ready = True
        logger.info("Scanning for QR codes")

    @app.on_exit(State.SCANNING)
    async def exit_scanning() -> None:
        global _camera_ready
        _camera_ready = False
        await asyncio.to_thread(_camera.close)
        logger.info("Stopped scanning")

    @app.task(every=config.SCAN_INTERVAL_SECONDS)
    async def scan_for_qr() -> None:
        if app.state is not State.SCANNING or not _camera_ready:
            return

        app.require(Capability.CAMERA)
        app.require(Capability.QR_SCAN)

        try:
            token = await asyncio.to_thread(_camera.read_qr)
        except CameraError as exc:
            logger.error("Camera read failed while scanning: %s", exc)
            await app.emit("scanning.failed", str(exc))
            return

        if token is None:
            return

        await app.emit("qr.detected", token)

    @app.on("qr.detected", state=State.SCANNING, capability=Capability.QR_SCAN)
    async def on_qr_detected(event: Event) -> None:
        logger.info("QR code detected; transitioning to verification")
        await app.transition(State.VERIFYING)
        await app.emit("verify.requested", event.payload)

    @app.on("scanning.failed", state=State.SCANNING, capability=Capability.CAMERA)
    async def on_scanning_failed(event: Event) -> None:
        logger.error("Scanning failed: %s", event.payload)
        await app.transition(State.ERROR)
