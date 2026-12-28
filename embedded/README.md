# INKOGNITO Embedded Runtime

The embedded kiosk is a small async event/state runtime. Features are added
with decorators, similar to routes in FastAPI:

```python
@app.on("qr.detected", state=State.SCANNING, capability=Capability.QR_SCAN)
async def on_qr(event: Event) -> None:
    await app.transition(State.VERIFYING)
```

`src/runtime.py` provides the runtime. Feature modules live under
`src/features/` and expose `register(app)`; `src/handlers.py` includes them
explicitly with `app.include(...)`, similar to FastAPI routers.

## Files

| File              | Purpose                                                                             |
| ----------------- | ----------------------------------------------------------------------------------- |
| `src/runtime.py`  | The runtime: `Kiosk`, `State`, `Capability`, `Event`, decorators, state transitions |
| `src/config.py`   | Environment configuration loaded from `.env`                                        |
| `src/api/`        | Backend HTTP client for printer status, claim, and result reporting                 |
| `src/camera/`     | OpenCV camera wrapper and pyzbar QR decoding                                        |
| `src/features/`   | Feature modules exposing `register(app)` handlers                                   |
| `src/app.py`      | Creates the single shared `app = Kiosk(...)` instance                               |
| `src/handlers.py` | Explicitly includes features with `app.include(...)`                                |
| `src/main.py`     | Entrypoint: starts the event loop and handles Ctrl+C / `SIGTERM`                    |
| `src/printer/`    | CUPS printer wrapper and ZIP archive extraction/options                             |
| `printer_docs/`   | Printer-specific CUPS option mapping and observed device notes                      |

The app starts in `State.IDLE`. The startup hook in
`src/features/testing.py` transitions it to `State.TESTING` and runs the
startup checks before moving to `State.SCANNING`.

## Configuration

Copy `.env.example` to `.env` and set the values for the kiosk:

| Variable | Default | Purpose |
|---|---|---|
| `PRINTER_DEVICE_URI` | none | CUPS device URI used to find the printer queue |
| `BACKEND_URL` | `http://localhost:8080` | Backend server base URL |
| `DEVICE_TOKEN` | none | Raw printer device token (falls back to `DEVICE_TOKEN_HASH`) |
| `CAMERA_DEVICE_URI` | `/dev/video0` | Camera device path |
| `CAMERA_WIDTH` | `640` | Camera capture width |
| `CAMERA_HEIGHT` | `480` | Camera capture height |
| `SCAN_INTERVAL_SECONDS` | `1.0` | Seconds between QR scan attempts |
| `TEST_RETRY_SECONDS` | `5.0` | Seconds before retrying failed startup checks |
| `PRINT_JOB_TIMEOUT_SECONDS` | `300.0` | Maximum wait for one CUPS print job before canceling and failing it |
| `SKIP_PRINTER` | `false` | Skip the startup printer check |
| `SKIP_CAMERA` | `false` | Skip the startup camera check |

## Startup test flow

On startup the kiosk enters `State.TESTING` and emits `testing.check`:

1. Runs `Camera.check()` unless `SKIP_CAMERA=true`.
2. Runs `Printer.check()` unless `SKIP_PRINTER=true`.
3. Calls `POST /printers/status` with `ONLINE` using `DEVICE_TOKEN`.

If all checks pass it transitions to `State.SCANNING`. Otherwise it logs the
failed checks and retries after `TEST_RETRY_SECONDS` while staying in
`State.TESTING`. On graceful shutdown it calls `POST /printers/status` with
`OFFLINE` on a best-effort basis (5-second timeout) if the printer was marked
`ONLINE`.

## Scanning flow

Entering `State.SCANNING` opens the camera. A periodic task runs every
`SCAN_INTERVAL_SECONDS` and only scans while the state is `SCANNING` and the
camera has finished opening:

1. Captures one low-resolution frame and decodes QR codes with pyzbar.
2. When a QR payload is found, emits `qr.detected`.
3. The handler transitions to `State.VERIFYING` and emits
   `verify.requested` with the scanned token.
4. Leaving `State.SCANNING` releases the camera.

`SKIP_CAMERA=true` only skips the startup check; scanning still requires a
camera. Camera open or read failures transition to `State.ERROR`.

## Verification flow

On `verify.requested` while in `State.VERIFYING`, the kiosk calls
`api.claim_print_request(token)`:

1. On `200 application/zip`, it logs the request/printer IDs and ZIP size,
   transitions to `State.PRINTING`, and emits `print.requested` with the
   `ClaimedPrintRequest` (ZIP bytes and IDs) for the printing feature.
2. On any backend error or non-200 response, it logs the HTTP status and detail
   and transitions back to `State.SCANNING`, reopening the camera for another
   scan.

Verification claims the request on the backend, so it consumes the QR code and
debits credits even if printing later fails.

## Printing flow

On `print.requested` while in `State.PRINTING`, the kiosk handles the claimed
ZIP in memory:

1. Extracts the archive into a fresh temporary directory after validating
   `manifest.json`, archive paths, and per-file SHA-256 checksums.
2. Prints each manifest file sequentially with `await printer.print_document(...)`
   using the manifest `copies` value, waiting for each CUPS job to complete.
   Each job times out after `PRINT_JOB_TIMEOUT_SECONDS`; persistent CUPS/IPP
   printer error reasons (e.g. `other-error`, `*-error`) or `job-stopped`, and a
   `COMPLETED` job reporting zero sheets or `job-completed-with-errors`, are
   treated as failures. Printer error reasons are confirmed for 2 seconds before
   canceling so transient/stale state does not abort a healthy job. On error or
   timeout the stuck CUPS job is canceled and the error message includes the
   available CUPS reasons/message.
3. Maps manifest settings to the Canon E3470 CUPS options stored in
   `printer_docs/e3470/options.json`: always `fit-to-page=true`, plus
   `ColorModel` (`RGB` or `Gray`) and `cupsPrintQuality`. The manifest's
   requested paper size/dimensions are ignored and no `PageSize` option is sent,
   so printing uses the printer queue's loaded/default paper (currently A4).
4. Reports `COMPLETED` if every file printed, otherwise `FAILED` with the
   collected CUPS job IDs and error message.
5. Deletes the temporary extracted files in all cases, even if printing or
   reporting fails.
6. After reporting the result:
   - If every file printed and the backend accepted the `COMPLETED` report,
     transitions back to `State.SCANNING`, reopening the camera for the next QR.
   - If printing failed, or the successful result could not be reported,
     transitions to `State.ERROR`, which requires manual intervention/restart.

Printing still never returns to a previous state on failure.

## Backend API client

All backend HTTP calls live in `src/api/client.py` and use the raw
`DEVICE_TOKEN` from configuration. Import the shared client with:

```python
from .api import api
```

Available methods:
- `await api.set_printer_status("ONLINE" | "OFFLINE")`
- `await api.claim_print_request(qr_token)` — returns the ZIP bytes plus
  `print_request_id` and `printer_id`
- `await api.report_print_result(print_request_id, "COMPLETED" | "FAILED", cups_job_id=..., message=...)`

Failed requests raise `APIError` with `.status_code` (or `None` for network
errors) and `.detail`.

## Camera adapter

`src/camera/` wraps `cv2.VideoCapture` and `pyzbar`. Its methods are blocking, so
call them from handlers with `await asyncio.to_thread(...)`.

- `camera.check()` opens the camera, reads one frame, and releases it. It is
  skipped when `SKIP_CAMERA=true` and raises `CameraError` on failure.
- `camera.open()` opens the configured device and applies `CAMERA_WIDTH` and
  `CAMERA_HEIGHT`.
- `camera.read_frame()` returns one BGR frame.
- `camera.read_qr()` captures a frame, converts it to grayscale, and returns the
  first UTF-8 QR payload or `None`.
- `camera.close()` releases the device.

## Printer adapter

`src/printer/` wraps CUPS and imports it lazily, so creating the printer and
calling `check()` do not touch CUPS when `SKIP_PRINTER=true`.

- `printer.check()` finds the CUPS queue matching `PRINTER_DEVICE_URI` and raises
  `PrinterError` if CUPS or the queue is unavailable. It is skipped when
  `SKIP_PRINTER=true`.
- `await printer.print_document(path, copies=1, options=None)` sends one file to
  CUPS with the `copies` option, waits for the job to reach `COMPLETED`, and
  raises `PrinterError` if the job is aborted, canceled, stopped, reports
  persistent fatal CUPS/IPP printer reasons, completes with zero sheets, or
  exceeds `PRINT_JOB_TIMEOUT_SECONDS`. Failure messages include CUPS
  `job-state-reasons`, `job-printer-state-reasons`, and
  `job-printer-state-message` when available. Stuck jobs are canceled on error
  or timeout. Await each call before starting the next file.
- `await printer.print_test_page()` sends a CUPS test page and waits for
  completion with the same failure handling.

Use the actual Canon Pixma E3470 queue URI for `PRINTER_DEVICE_URI` (check with
`lpstat -v`). Printer-specific CUPS option mappings and observed device notes
live in `printer_docs/e3470/`.

### Manual scan test

Point a QR code at the camera and run:

```sh
cd embedded
uv run python manual_scan_test.py
```

The script prints each newly detected QR payload every `SCAN_INTERVAL_SECONDS`.
With `VERIFY_SCANNED_QR = True` (the default at the top of the script), it also
calls the backend claim endpoint and prints whether the QR was verified, along
with the request/printer IDs and ZIP size. Set `VERIFY_SCANNED_QR = False` to
scan only. Note that verification consumes the QR code and debits credits.

## Quick start

```sh
cd embedded
uv run python -m src.main          # starts in IDLE, enters TESTING, runs until Ctrl+C / SIGTERM
uv run python manual_scan_test.py  # manual camera/QR scan test
uv run pytest tests/test_runtime.py
```

The runtime tests use only the standard library + `pytest`.

The real printer test is skipped by default. Run it explicitly to send a single
CUPS test page to the configured printer:

```sh
RUN_PRINTER_TESTS=1 uv run pytest tests/test_printer.py
```

## Orange Pi (Armbian) setup

`pyzbar` needs the system zbar library:

```sh
sudo apt install libzbar0
```

Make sure the kiosk user is in the `video` group to access `/dev/video*`.

## Core concepts

- **State** — what the kiosk is currently doing: `TESTING`, `IDLE`, `SCANNING`,
  `VERIFYING`, `PRINTING`, `ERROR`.
- **Capability** — an action allowed only in certain states (for example,
  `CAMERA` and `QR_SCAN` are only allowed in `SCANNING`; `PRINT` only in
  `PRINTING`).
- **Event** — a named message with an optional payload (`Event(name, payload)`).
- **Handler** — an async or sync function registered with a decorator that
  runs when an event matches (and optional state/capability filters pass).

## Adding handlers with decorators

Feature handlers live in modules under `src/features/`. Each module exposes a
`register(app)` function containing its decorators, and `src/handlers.py`
includes it explicitly:

```python
# src/features/example.py
from ..runtime import Kiosk

def register(app: Kiosk) -> None:
    @app.on("qr.detected")
    async def on_qr(event) -> None:
        ...
```

```python
# src/handlers.py
from .app import app
from .features import example

app.include(example.register)
```

From a feature module, import what you need from `..runtime` (for example
`Capability`, `Event`, `Kiosk`, `State`). The decorators below go inside
`register(app)`.

### `@app.on(event, state=None, capability=None)`

Registers an event handler. The handler receives one argument: an `Event`
object. `event.payload` is whatever was passed to `emit()`.

```python
@app.on("qr.detected", state=State.SCANNING, capability=Capability.QR_SCAN)
async def on_qr(event: Event) -> None:
    print("Scanned:", event.payload)
    await app.transition(State.VERIFYING)
```

- `state=` is optional: if given, the handler only runs while `app.state` is
  that state.
- `capability=` is optional: if given, the handler only runs while the current
  state allows that capability.
- Multiple handlers can listen to the same event. They run one after another
  in registration order.
- Non-matching handlers are simply skipped (no error).
- If a handler raises an exception, the runtime logs it and keeps running;
  the state does not change automatically.

### `@app.on_enter(state)` and `@app.on_exit(state)`

Lifecycle hooks for a state. They are awaited as part of `transition()`:
**all `on_exit(old_state)` hooks run first, then the state changes, then all
`on_enter(new_state)` hooks run.**

```python
@app.on_enter(State.SCANNING)
async def start_camera() -> None:
    app.require(Capability.CAMERA)
    camera.start()

@app.on_exit(State.SCANNING)
async def stop_camera() -> None:
    await asyncio.to_thread(camera.stop)
```

Use `on_enter` to acquire resources and `on_exit` to release them. On
shutdown, the runtime also runs the current state's `on_exit` hooks so
resources like the camera are released.

**Do not call `app.transition()` from inside an `on_enter`/`on_exit` hook.**
The runtime raises `RuntimeError` to prevent recursion/deadlocks. If a hook
needs to cause a transition, emit an event and let a normal event handler do
the transition:

```python
@app.on_enter(State.VERIFYING)
async def start_verification() -> None:
    await app.emit("verify.requested")

@app.on("verify.requested", state=State.VERIFYING, capability=Capability.VERIFY)
async def verify(event: Event) -> None:
    # ... do work ...
    await app.transition(State.PRINTING)
```

### `@app.task(every=...)`

Registers a background task.

```python
@app.task(every=5.0)
async def poll_printer_status() -> None:
    ...

@app.task(every=None)
async def run_once_at_startup() -> None:
    ...
```

- `every=None` runs once when the loop starts.
- `every=<seconds>` runs immediately at startup, then waits that many seconds
  between runs. Runs never overlap with themselves.
- All periodic tasks are cancelled when `app.stop()` is called.
- Tasks can be `async def` or plain `def` (plain functions run in a worker
  thread). Keep them non-blocking for async tasks because they share the event
  loop.

### `@app.on_startup` and `@app.on_shutdown`

```python
@app.on_startup
async def startup() -> None:
    ...

@app.on_shutdown
async def shutdown() -> None:
    ...
```

Startup hooks run before the initial state's `on_enter` hooks. Shutdown hooks
run after the current state's `on_exit` hooks, during graceful shutdown.

## Events: emitting and threads

Emit an event from async code / handlers:

```python
await app.emit("qr.detected", payload="some-qr-data")
```

The event is queued and processed after the current handler returns.

If you need to emit from another OS thread (for example, a camera capture
thread or a library callback), use `emit_threadsafe` instead:

```python
app.emit_threadsafe("qr.detected", payload="some-qr-data")
```

`emit_threadsafe` is safe to call from any thread while the loop is running.
It only works after `app.run()` has started; events emitted before `run()` or
after shutdown are logged and dropped. Never call `asyncio.Queue`/`await
app.emit()` directly from a non-async thread.

## States: who changes them and how?

**Only code that explicitly calls `await app.transition(State.X)` changes
the state.** The runtime does not automatically move between states based on
timeouts, errors, or events. Nothing happens just because an event was
emitted — a handler (or task) must decide to transition.

Typical places that call `transition()`:

1. **Event handlers** — e.g. after a QR is detected, transition
   `SCANNING -> VERIFYING`.
2. **Tasks** — e.g. retry failed startup checks while staying in `TESTING`.
3. **Normal code in a handler** — after verification succeeds/fails,
   transition to `PRINTING` or back to `SCANNING`.

State hooks (`on_enter` / `on_exit`) must **not** call `transition()`; emit an
event instead (see above).

`transition()` behavior:

- If `new_state` is already the current state, it does nothing (hooks do not
  run again).
- Calls exit hooks for the old state, updates `app.state`, then calls enter
  hooks for the new state.
- Transitions are serialized with a lock, so concurrent calls are safe.
- There is no built-in allowed-transition table; any state can transition to
  any other state. State restrictions are enforced through capabilities and
  handler filters.

Read the current state with `app.state`:

```python
if app.state is State.SCANNING:
    ...
```

### Example: scanning → verifying → printing

```python
@app.on("qr.detected", state=State.SCANNING, capability=Capability.QR_SCAN)
async def on_qr(event: Event) -> None:
    # Event handler decides to leave SCANNING.
    await app.transition(State.VERIFYING)
    await app.emit("verify.requested", event.payload)

@app.on("verify.requested", state=State.VERIFYING, capability=Capability.VERIFY)
async def verify(event: Event) -> None:
    try:
        job = await asyncio.to_thread(backend.verify_and_download, event.payload)
    except Exception as exc:
        await app.emit("verify.failed", str(exc))
        return

    await app.transition(State.PRINTING)
    await app.emit("print.requested", job)

@app.on("print.requested", state=State.PRINTING, capability=Capability.PRINT)
async def print_job(event: Event) -> None:
    try:
        await printer.print_document(event.payload)
    except Exception as exc:
        # Report FAILED and transition to ERROR for manual intervention.
        logger.error("Print failed: %s", exc)
        return
    # Report COMPLETED, then transition back to SCANNING if reporting succeeded.
```

Because `transition()` awaits the exit/enter hooks, keep hooks fast (start/stop
resources, emit events) rather than doing long network or print work inside
them.

## Capabilities

Capabilities restrict what each state is allowed to do:

| State | Allowed capabilities |
|---|---|
| `TESTING` | none |
| `IDLE` | none |
| `SCANNING` | `CAMERA`, `QR_SCAN` |
| `VERIFYING` | `VERIFY` |
| `PRINTING` | `PRINT` |
| `ERROR` | none |

Check or enforce them from any handler/hook/task:

```python
app.allows(Capability.PRINT)      # -> bool
app.require(Capability.PRINT)     # raises CapabilityDenied if not allowed
```

`CapabilityDenied` is a `RuntimeError` with `.capability` and `.state`
attributes. In handlers/hooks, an uncaught exception is logged by the runtime
and the loop continues; catch it yourself if you need custom handling.

For event handlers, you can also declare the capability in the decorator; the
handler is skipped automatically when the current state doesn't allow it:

```python
@app.on("qr.detected", capability=Capability.QR_SCAN)
async def on_qr(event: Event) -> None:
    ...
```

To add a new state or capability, update `State`, `Capability`, and
`STATE_CAPABILITIES` in `src/runtime.py`.

## Async vs sync handlers

Handlers can be written either way:

```python
@app.on("ping")
async def async_handler(event: Event) -> None:
    ...

@app.on("ping")
def sync_handler(event: Event) -> None:
    # Run in a worker thread by the runtime, so blocking calls are safe.
    requests.get(...)
```

- `async def` handlers are awaited directly on the event loop. Do not make
  blocking calls in them unless wrapped in `await asyncio.to_thread(...)`.
- Plain `def` handlers are executed with `asyncio.to_thread(...)`. Use this for
  blocking work such as `requests`, `pycups`, or file I/O.
- Event handling is sequential: the next event waits for the current handler
  to finish. Keep long-running work out of handlers, or offload it to a
  background task.

## Run-loop lifecycle

When `await app.run()` starts:

1. `on_startup` hooks run in registration order.
2. `on_enter` hooks for the initial state run (if the state did not change
   during startup).
3. The event queue consumer starts.
4. Registered `@app.task` tasks start.
5. The app runs until `app.stop()` is called (Ctrl+C / `SIGTERM` in `main.py`).
6. Event consumer and tasks are cancelled.
7. `on_exit` hooks for the current state run.
8. `on_shutdown` hooks run.

`main.py` imports `src/handlers.py` before calling `app.run()`, which is what
includes all features with `app.include(...)`. Keep feature modules under
`src/features/` and add their `register` functions in `src/handlers.py` (or
make sure any additional module is imported before `app.run()`).
