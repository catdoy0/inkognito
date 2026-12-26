"""Shared kiosk app instance.

`main.py` runs this app, and `handlers.py` registers features on it.
"""

from .runtime import Kiosk, State

app = Kiosk(initial_state=State.IDLE)
