"""Small decorator-based async runtime for the kiosk.

Usage:

    app = Kiosk(initial_state=State.IDLE)

    @app.on("qr.detected", state=State.SCANNING, capability=Capability.QR_SCAN)
    async def on_qr(event: Event) -> None:
        await app.transition(State.VERIFYING)

    await app.run()

Handlers are registered with decorators, just like routes in FastAPI. The
runtime owns a single event queue and dispatches events to matching handlers.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable

logger = logging.getLogger(__name__)

Handler = Callable[..., Any]


class State(str, Enum):
    TESTING = "testing"
    IDLE = "idle"
    SCANNING = "scanning"
    VERIFYING = "verifying"
    PRINTING = "printing"
    ERROR = "error"


class Capability(str, Enum):
    CAMERA = "camera"
    QR_SCAN = "qr_scan"
    VERIFY = "verify"
    PRINT = "print"


# Only these capabilities are allowed in each state. Anything else is rejected
# by require() and filtered out when events are dispatched.
STATE_CAPABILITIES: dict[State, frozenset[Capability]] = {
    State.TESTING: frozenset(),
    State.IDLE: frozenset(),
    State.SCANNING: frozenset({Capability.CAMERA, Capability.QR_SCAN}),
    State.VERIFYING: frozenset({Capability.VERIFY}),
    State.PRINTING: frozenset({Capability.PRINT}),
    State.ERROR: frozenset(),
}


class CapabilityDenied(RuntimeError):
    """Raised when code tries to use a capability its current state forbids."""

    def __init__(self, capability: Capability, state: State):
        self.capability = capability
        self.state = state
        super().__init__(
            f"Capability {capability.value!r} is not allowed in state {state.value!r}"
        )


@dataclass(frozen=True)
class Event:
    name: str
    payload: Any = None


@dataclass(frozen=True)
class _Handler:
    fn: Handler
    state: State | None
    capability: Capability | None


def _is_async_callable(fn: Handler) -> bool:
    return inspect.iscoroutinefunction(fn) or inspect.iscoroutinefunction(
        getattr(fn, "__call__", None)
    )


class Kiosk:
    """Event-driven state machine with async decorator handlers."""

    def __init__(self, initial_state: State = State.IDLE):
        self._state = initial_state
        self._handlers: dict[str, list[_Handler]] = defaultdict(list)
        self._enter_handlers: dict[State, list[Handler]] = defaultdict(list)
        self._exit_handlers: dict[State, list[Handler]] = defaultdict(list)
        self._startup_handlers: list[Handler] = []
        self._shutdown_handlers: list[Handler] = []
        self._periodic_tasks: list[tuple[float | None, Handler]] = []

        self._queue: asyncio.Queue[Event] = asyncio.Queue()
        self._stop_event = asyncio.Event()
        self._state_lock = asyncio.Lock()
        self._transition_task: asyncio.Task[Any] | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._running = False

    # ------------------------------------------------------------------
    # Feature registration and decorators
    # ------------------------------------------------------------------
    def include(self, register: Callable[[Kiosk], None]) -> None:
        """Register a feature on this app, like including a router."""
        register(self)

    def on(
        self,
        event: str,
        *,
        state: State | None = None,
        capability: Capability | None = None,
    ):
        """Register a handler for an event.

        If `state` is given, the handler only runs while the app is in that
        state. If `capability` is given, it additionally only runs when that
        capability is allowed in the current state.
        """

        def decorator(fn: Handler) -> Handler:
            self._handlers[event].append(
                _Handler(fn=fn, state=state, capability=capability)
            )
            return fn

        return decorator

    def on_enter(self, state: State):
        """Register a hook that runs when entering a state."""

        def decorator(fn: Handler) -> Handler:
            self._enter_handlers[state].append(fn)
            return fn

        return decorator

    def on_exit(self, state: State):
        """Register a hook that runs when leaving a state."""

        def decorator(fn: Handler) -> Handler:
            self._exit_handlers[state].append(fn)
            return fn

        return decorator

    def on_startup(self, fn: Handler) -> Handler:
        """Register a hook that runs once when the event loop starts."""

        self._startup_handlers.append(fn)
        return fn

    def on_shutdown(self, fn: Handler) -> Handler:
        """Register a hook that runs once when the event loop stops."""

        self._shutdown_handlers.append(fn)
        return fn

    def task(self, *, every: float | None = None):
        """Register a background task.

        With `every=None` it runs once at startup. Otherwise it runs
        immediately and then repeats every `every` seconds.
        """

        def decorator(fn: Handler) -> Handler:
            self._periodic_tasks.append((every, fn))
            return fn

        return decorator

    # ------------------------------------------------------------------
    # State and capabilities
    # ------------------------------------------------------------------
    @property
    def state(self) -> State:
        return self._state

    def allows(self, capability: Capability) -> bool:
        return capability in STATE_CAPABILITIES.get(self._state, frozenset())

    def require(self, capability: Capability) -> None:
        """Raise CapabilityDenied if the current state does not allow it."""
        if not self.allows(capability):
            raise CapabilityDenied(capability, self._state)

    async def transition(self, new_state: State) -> None:
        """Change state, running exit hooks then enter hooks."""
        current_task = asyncio.current_task()
        if current_task is not None and current_task is self._transition_task:
            raise RuntimeError(
                "Cannot call transition() from inside a state hook; emit an event instead"
            )

        async with self._state_lock:
            if new_state is self._state:
                return

            self._transition_task = current_task
            old_state = self._state
            try:
                for fn in self._exit_handlers.get(old_state, ()):
                    await self._call_safe(fn, f"exit:{old_state.value}")

                self._state = new_state
                logger.info("state %s -> %s", old_state.value, new_state.value)

                for fn in self._enter_handlers.get(new_state, ()):
                    await self._call_safe(fn, f"enter:{new_state.value}")
            finally:
                self._transition_task = None

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    async def emit(self, event: str, payload: Any = None) -> None:
        """Queue an event to be handled by matching handlers."""
        self._queue.put_nowait(Event(name=event, payload=payload))

    def emit_threadsafe(self, event: str, payload: Any = None) -> None:
        """Queue an event from another thread (camera thread, callbacks, etc.)."""
        loop = self._loop
        if loop is None or loop.is_closed():
            logger.warning("Dropping event %r: loop is not running", event)
            return
        try:
            loop.call_soon_threadsafe(
                self._queue.put_nowait, Event(name=event, payload=payload)
            )
        except RuntimeError:
            logger.warning("Dropping event %r: loop is closed", event)

    # ------------------------------------------------------------------
    # Run loop
    # ------------------------------------------------------------------
    async def run(self) -> None:
        """Run until stop() is called, dispatching events and tasks."""
        if self._running:
            raise RuntimeError("Kiosk.run() is already running")

        self._running = True
        self._loop = asyncio.get_running_loop()
        initial_state = self._state
        workers: list[asyncio.Task[Any]] = []

        try:
            for fn in self._startup_handlers:
                await self._call_safe(fn, "startup")

            if self._state is initial_state:
                for fn in self._enter_handlers.get(initial_state, ()):
                    await self._call_safe(fn, f"enter:{initial_state.value}")

            workers.append(
                asyncio.create_task(self._consume_events(), name="kiosk-events")
            )
            for every, fn in self._periodic_tasks:
                workers.append(
                    asyncio.create_task(
                        self._run_periodic(every, fn),
                        name=f"kiosk-task:{getattr(fn, '__name__', fn)}",
                    )
                )

            await self._stop_event.wait()
        finally:
            for task in workers:
                task.cancel()
            await asyncio.gather(*workers, return_exceptions=True)

            for fn in self._exit_handlers.get(self._state, ()):
                await self._call_safe(fn, f"exit:{self._state.value}")

            for fn in self._shutdown_handlers:
                await self._call_safe(fn, "shutdown")

            self._running = False
            self._loop = None

    def stop(self) -> None:
        """Ask run() to stop and clean up."""
        self._stop_event.set()

    async def _consume_events(self) -> None:
        while True:
            event = await self._queue.get()
            try:
                await self._dispatch(event)
            finally:
                self._queue.task_done()

    async def _dispatch(self, event: Event) -> None:
        handlers = self._handlers.get(event.name, ())
        if not handlers:
            logger.debug("No handler for event %r", event.name)
            return

        for entry in handlers:
            if entry.state is not None and entry.state is not self._state:
                continue
            if entry.capability is not None and not self.allows(entry.capability):
                continue
            await self._call_safe(entry.fn, f"event:{event.name}", event)

    async def _run_periodic(self, every: float | None, fn: Handler) -> None:
        while True:
            await self._call_safe(fn, f"task:{getattr(fn, '__name__', fn)}")
            if every is None:
                return
            await asyncio.sleep(every)

    async def _call_safe(self, fn: Handler, label: str, *args: Any) -> None:
        """Run an async handler directly or a sync handler in a worker thread."""
        try:
            if _is_async_callable(fn):
                await fn(*args)
            else:
                result = await asyncio.to_thread(fn, *args)
                if inspect.isawaitable(result):
                    await result
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Unhandled error in %s handler %s", label, fn)
