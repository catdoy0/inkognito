"""Add all kiosk features here using the @app decorators.

Example:

    from .app import app
    from .runtime import Capability, Event, State

    @app.on("qr.detected", state=State.SCANNING, capability=Capability.QR_SCAN)
    async def on_qr_detected(event: Event) -> None:
        await app.transition(State.VERIFYING)

    @app.on_enter(State.SCANNING)
    async def start_camera() -> None:
        ...

    @app.task(every=5.0)
    async def poll_printer_status() -> None:
        ...
"""

from .app import app
from .runtime import Capability, Event, State


@app.on_startup
async def start_testing() -> None:
    """Move from the initial IDLE state into the startup test state."""
    await app.transition(State.TESTING)
