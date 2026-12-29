from __future__ import annotations

import logging

from ..api import APIError, api
from ..runtime import Capability, Event, Kiosk, State

logger = logging.getLogger(__name__)


def register(app: Kiosk) -> None:
    @app.on("verify.requested", state=State.VERIFYING, capability=Capability.VERIFY)
    async def verify_qr(event: Event) -> None:
        token = event.payload

        try:
            claim = await api.claim_print_request(token)
        except APIError as exc:
            status = f" (HTTP {exc.status_code})" if exc.status_code else ""
            logger.warning(
                "Verification failed%s: %s; returning to scanning",
                status,
                exc.detail,
            )
            await app.transition(State.SCANNING)
            return

        logger.info(
            "Print request %s claimed (printer %s, %s ZIP bytes); transitioning to printing",
            claim.print_request_id,
            claim.printer_id,
            len(claim.zip_bytes),
        )
        await app.transition(State.PRINTING)
        await app.emit("print.requested", claim)
