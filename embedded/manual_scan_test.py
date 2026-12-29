"""
Manual camera/QR scan tester.

Run from the embedded directory:

    uv run python manual_scan_test.py

Point a QR code at the camera. Each newly detected QR payload is printed. With
VERIFY_SCANNED_QR enabled, the token is also sent to the backend claim endpoint
and the verified/not-verified result is printed.

WARNING: verification claims the print request, which consumes the QR code and
debits credits. Set VERIFY_SCANNED_QR = False to test scanning only.
"""

from __future__ import annotations

import asyncio

from src import config
from src.api import APIError, api
from src.camera import Camera, CameraError

# ============================== CONFIG ==============================
VERIFY_SCANNED_QR = True
# =====================================================================


async def _verify_qr(token: str) -> None:
    try:
        claimed = await api.claim_print_request(token)
    except APIError as exc:
        if exc.status_code is None:
            print(f"  Verified: NO (network error: {exc.detail})", flush=True)
        else:
            print(
                f"  Verified: NO (HTTP {exc.status_code}: {exc.detail})",
                flush=True,
            )
        return

    print("  Verified: YES", flush=True)
    print(f"  print_request_id: {claimed.print_request_id}", flush=True)
    print(f"  printer_id: {claimed.printer_id}", flush=True)
    print(f"  zip_size_bytes: {len(claimed.zip_bytes)}", flush=True)


async def run() -> None:
    camera = Camera()

    print("Manual QR scan test", flush=True)
    print(f"Camera: {camera.device_uri} ({camera.width}x{camera.height})", flush=True)
    print(f"Scan interval: {config.SCAN_INTERVAL_SECONDS}s", flush=True)
    print(f"Backend: {config.BACKEND_URL}", flush=True)
    print(f"Verify scanned QR: {VERIFY_SCANNED_QR}", flush=True)
    if VERIFY_SCANNED_QR:
        print(
            "Warning: verification calls POST /printers/claim_print_request "
            "and consumes the QR code/debits credits.",
            flush=True,
        )
    print("Point a QR code at the camera. Press Ctrl+C to stop.", flush=True)
    print("-" * 72, flush=True)

    try:
        await asyncio.to_thread(camera.open)
    except CameraError as exc:
        print(f"Camera error: {exc}", flush=True)
        return

    last_token: str | None = None
    try:
        while True:
            try:
                token = await asyncio.to_thread(camera.read_qr)
            except CameraError as exc:
                print(f"Camera read error: {exc}", flush=True)
                last_token = None
            else:
                if token is None:
                    last_token = None
                elif token != last_token:
                    last_token = token
                    print(f"Scanned: {token}", flush=True)
                    if VERIFY_SCANNED_QR:
                        await _verify_qr(token)
                    else:
                        print(
                            "  Verification: skipped (VERIFY_SCANNED_QR=false)",
                            flush=True,
                        )
            await asyncio.sleep(config.SCAN_INTERVAL_SECONDS)
    finally:
        await asyncio.to_thread(camera.close)


def main() -> None:
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)


if __name__ == "__main__":
    main()
