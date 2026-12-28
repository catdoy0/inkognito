from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

import httpx

from .. import config


class APIError(Exception):
    """Backend communication or response error."""

    def __init__(self, detail: str, status_code: int | None = None):
        self.detail = detail
        self.status_code = status_code
        super().__init__(detail)


@dataclass(frozen=True)
class PrinterStatusResponse:
    printer_id: int
    status: str


@dataclass(frozen=True)
class ClaimedPrintRequest:
    zip_bytes: bytes
    print_request_id: int
    printer_id: int


@dataclass(frozen=True)
class PrintResultResponse:
    print_request_id: int
    printer_id: int
    print_request_status: str
    job_status: str
    cups_job_id: str | None
    message: str | None


class APIClient:
    def __init__(
        self,
        base_url: str | None = None,
        device_token: str | None = None,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: float = 30.0,
    ):
        self._base_url = (base_url or config.BACKEND_URL).rstrip("/")
        self._device_token = (
            device_token if device_token is not None else config.DEVICE_TOKEN
        )
        self._transport = transport
        self._timeout = timeout

    def _require_device_token(self) -> str:
        if not self._device_token:
            raise APIError("DEVICE_TOKEN is not configured")
        return self._device_token

    async def _post(
        self,
        path: str,
        payload: dict[str, Any],
    ) -> httpx.Response:
        try:
            async with httpx.AsyncClient(
                base_url=self._base_url,
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.post(path, json=payload)
        except httpx.HTTPError as exc:
            reason = f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__
            raise APIError(f"Backend request failed: {reason}") from exc

        if response.status_code != 200:
            raise APIError(
                self._error_detail(response),
                status_code=response.status_code,
            )
        return response

    @staticmethod
    def _error_detail(response: httpx.Response) -> str:
        fallback = f"Backend returned HTTP {response.status_code}"
        try:
            body = response.json()
        except ValueError:
            return fallback
        if isinstance(body, dict):
            detail = body.get("detail")
            if isinstance(detail, str) and detail:
                return detail
            if detail is not None:
                return str(detail)
        return fallback

    @staticmethod
    def _json_object(response: httpx.Response) -> dict[str, Any]:
        try:
            body = response.json()
        except ValueError as exc:
            raise APIError(
                "Backend returned invalid JSON",
                status_code=response.status_code,
            ) from exc
        if not isinstance(body, dict):
            raise APIError(
                "Backend returned unexpected JSON",
                status_code=response.status_code,
            )
        return body

    async def set_printer_status(
        self,
        status: Literal["ONLINE", "OFFLINE"],
    ) -> PrinterStatusResponse:
        response = await self._post(
            "/printers/status",
            {
                "device_token": self._require_device_token(),
                "status": status,
            },
        )
        body = self._json_object(response)
        try:
            return PrinterStatusResponse(
                printer_id=int(body["printer_id"]),
                status=str(body["status"]),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise APIError(
                "Backend returned an invalid printer status response",
                status_code=response.status_code,
            ) from exc

    async def claim_print_request(self, qr_token: str) -> ClaimedPrintRequest:
        response = await self._post(
            "/printers/claim_print_request",
            {
                "qr_token": qr_token,
                "device_token": self._require_device_token(),
            },
        )
        try:
            print_request_id = int(response.headers["X-Print-Request-ID"])
            printer_id = int(response.headers["X-Printer-ID"])
        except (KeyError, ValueError) as exc:
            raise APIError(
                "Backend claim response is missing valid request/printer IDs",
                status_code=response.status_code,
            ) from exc
        return ClaimedPrintRequest(
            zip_bytes=response.content,
            print_request_id=print_request_id,
            printer_id=printer_id,
        )

    async def report_print_result(
        self,
        print_request_id: int,
        status: Literal["COMPLETED", "FAILED"],
        *,
        cups_job_id: str | None = None,
        message: str | None = None,
    ) -> PrintResultResponse:
        response = await self._post(
            "/printers/report_print_result",
            {
                "device_token": self._require_device_token(),
                "print_request_id": print_request_id,
                "status": status,
                "cups_job_id": cups_job_id,
                "message": message,
            },
        )
        body = self._json_object(response)
        try:
            return PrintResultResponse(
                print_request_id=int(body["print_request_id"]),
                printer_id=int(body["printer_id"]),
                print_request_status=str(body["print_request_status"]),
                job_status=str(body["job_status"]),
                cups_job_id=body.get("cups_job_id"),
                message=body.get("message"),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise APIError(
                "Backend returned an invalid print result response",
                status_code=response.status_code,
            ) from exc


api = APIClient()
