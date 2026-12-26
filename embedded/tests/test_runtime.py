import asyncio
import threading

import pytest

from src.runtime import Capability, CapabilityDenied, Event, Kiosk, State


def test_capabilities_follow_state():
    async def scenario():
        app = Kiosk(State.SCANNING)
        app.require(Capability.CAMERA)
        app.require(Capability.QR_SCAN)
        with pytest.raises(CapabilityDenied):
            app.require(Capability.PRINT)

        await app.transition(State.PRINTING)
        app.require(Capability.PRINT)
        with pytest.raises(CapabilityDenied):
            app.require(Capability.CAMERA)

    asyncio.run(scenario())


def test_event_handlers_can_be_async_or_sync():
    async def scenario():
        app = Kiosk(State.IDLE)
        calls: list[str] = []
        threads: list[int] = []

        @app.on("hello")
        async def async_handler(event: Event):
            calls.append(f"async:{event.payload}")

        @app.on("hello")
        def sync_handler(event: Event):
            threads.append(threading.get_ident())
            calls.append(f"sync:{event.payload}")

        runner = asyncio.create_task(app.run())
        try:
            await asyncio.sleep(0)
            await app.emit("hello", "world")
            await asyncio.sleep(0.05)
        finally:
            app.stop()
            await asyncio.wait_for(runner, 2)

        assert calls == ["async:world", "sync:world"]
        assert threads and threads[0] != threading.get_ident()

    asyncio.run(scenario())


def test_handlers_are_filtered_by_state_and_capability():
    async def scenario():
        app = Kiosk(State.SCANNING)
        calls: list[str] = []

        @app.on("ping", state=State.SCANNING, capability=Capability.QR_SCAN)
        async def on_scanning(event: Event):
            calls.append(f"scanning:{event.payload}")

        @app.on("ping", capability=Capability.PRINT)
        async def on_printing(event: Event):
            calls.append(f"printing:{event.payload}")

        runner = asyncio.create_task(app.run())
        try:
            await asyncio.sleep(0)
            await app.emit("ping", 1)
            await asyncio.sleep(0.05)
            assert calls == ["scanning:1"]

            await app.transition(State.PRINTING)
            await app.emit("ping", 2)
            await asyncio.sleep(0.05)
            assert calls == ["scanning:1", "printing:2"]
        finally:
            app.stop()
            await asyncio.wait_for(runner, 2)

    asyncio.run(scenario())


def test_state_hooks_run_in_order():
    async def scenario():
        app = Kiosk(State.IDLE)
        events: list[str] = []

        @app.on_exit(State.IDLE)
        async def exit_idle():
            events.append("exit-idle")

        @app.on_enter(State.SCANNING)
        async def enter_scanning():
            events.append("enter-scanning")

        await app.transition(State.SCANNING)
        await app.transition(State.SCANNING)
        assert events == ["exit-idle", "enter-scanning"]

    asyncio.run(scenario())


def test_initial_state_hook_and_periodic_task_run():
    async def scenario():
        app = Kiosk(State.SCANNING)
        ticks = 0
        entered = False

        @app.on_enter(State.SCANNING)
        async def on_enter_scanning():
            nonlocal entered
            entered = True

        @app.task(every=0.01)
        async def tick():
            nonlocal ticks
            ticks += 1

        runner = asyncio.create_task(app.run())
        try:
            await asyncio.sleep(0.06)
        finally:
            app.stop()
            await asyncio.wait_for(runner, 2)

        assert entered
        assert ticks >= 2

    asyncio.run(scenario())


def test_emit_threadsafe_from_another_thread():
    async def scenario():
        app = Kiosk(State.IDLE)
        received = []
        got_event = asyncio.Event()

        @app.on("from-thread")
        async def on_from_thread(event: Event):
            received.append(event.payload)
            got_event.set()

        runner = asyncio.create_task(app.run())
        try:
            await asyncio.sleep(0)
            thread = threading.Thread(
                target=app.emit_threadsafe, args=("from-thread", 123)
            )
            thread.start()
            await asyncio.wait_for(got_event.wait(), 1)
            thread.join()
        finally:
            app.stop()
            await asyncio.wait_for(runner, 2)

        assert received == [123]

    asyncio.run(scenario())


def test_shutdown_hooks_run():
    async def scenario():
        app = Kiosk(State.IDLE)
        cleaned_up = False

        @app.on_shutdown
        async def cleanup():
            nonlocal cleaned_up
            cleaned_up = True

        runner = asyncio.create_task(app.run())
        await asyncio.sleep(0)
        app.stop()
        await asyncio.wait_for(runner, 2)
        assert cleaned_up

    asyncio.run(scenario())
