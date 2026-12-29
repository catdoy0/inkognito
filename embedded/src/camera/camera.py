from __future__ import annotations

import logging
from typing import Any

import cv2
from pyzbar.pyzbar import ZBarSymbol, decode

from .. import config

logger = logging.getLogger(__name__)


class CameraError(RuntimeError):
    """Camera capture or hardware error."""


class Camera:
    def __init__(
        self,
        device_uri: str = config.CAMERA_DEVICE_URI,
        width: int = config.CAMERA_WIDTH,
        height: int = config.CAMERA_HEIGHT,
    ):
        self.device_uri = device_uri
        self.width = width
        self.height = height
        self._capture: cv2.VideoCapture | None = None

    def _new_capture(self) -> cv2.VideoCapture:
        try:
            capture = cv2.VideoCapture(self.device_uri)
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        except Exception as exc:
            raise CameraError(
                f"Could not initialize camera {self.device_uri}: {exc}"
            ) from exc
        return capture

    def check(self) -> None:
        if config.SKIP_CAMERA:
            logger.info("Camera check skipped (SKIP_CAMERA=true)")
            return

        capture: cv2.VideoCapture | None = None
        try:
            capture = self._new_capture()
            if not capture.isOpened():
                raise CameraError(f"Could not open camera {self.device_uri}")
            ok, frame = capture.read()
            if not ok or frame is None:
                raise CameraError(f"Camera {self.device_uri} did not return a frame")
        except CameraError:
            raise
        except Exception as exc:
            raise CameraError(
                f"Camera check failed for {self.device_uri}: {exc}"
            ) from exc
        finally:
            if capture is not None:
                capture.release()
        logger.info("Camera check passed")

    def open(self) -> None:
        if self._capture is not None:
            return
        capture = self._new_capture()
        if not capture.isOpened():
            capture.release()
            raise CameraError(f"Could not open camera {self.device_uri}")
        self._capture = capture
        logger.info(
            "Camera opened: %s (%sx%s)",
            self.device_uri,
            self.width,
            self.height,
        )

    def read_frame(self) -> Any:
        if self._capture is None:
            raise CameraError("Camera is not open")
        try:
            ok, frame = self._capture.read()
        except Exception as exc:
            raise CameraError(f"Camera read failed: {exc}") from exc
        if not ok or frame is None:
            raise CameraError(f"Camera {self.device_uri} did not return a frame")
        return frame

    def close(self) -> None:
        if self._capture is None:
            return
        self._capture.release()
        self._capture = None
        logger.info("Camera closed")

    @staticmethod
    def decode_qr(frame: Any) -> str | None:
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            results = decode(gray, symbols=[ZBarSymbol.QRCODE])
        except Exception as exc:
            raise CameraError(f"QR decode failed: {exc}") from exc
        if not results:
            return None
        try:
            return results[0].data.decode("utf-8")
        except UnicodeDecodeError:
            logger.warning("Ignoring QR code with non-UTF-8 payload")
            return None

    def read_qr(self) -> str | None:
        return self.decode_qr(self.read_frame())
