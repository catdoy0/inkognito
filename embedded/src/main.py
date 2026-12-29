from __future__ import annotations

import asyncio
import logging
import signal

from . import handlers  # noqa: F401 - registers handlers on the app
from .app import app


async def run() -> None:
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, app.stop)
        except (NotImplementedError, RuntimeError):
            pass
    await app.run()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    print("started")
    asyncio.run(run())


if __name__ == "__main__":
    main()
