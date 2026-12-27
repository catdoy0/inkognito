import hashlib
import secrets
from datetime import UTC, datetime


def generate_qr_token() -> str:
    """Return a high-entropy opaque token to encode in the QR code."""
    return secrets.token_urlsafe(16)


def hash_qr_token(token: str) -> str:
    """Hash a QR token for storage/lookup; only the hash is persisted."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def is_qr_expired(expires_at: datetime | None, now: datetime | None = None) -> bool:
    """Return whether a QR expiry timestamp has passed (naive values are UTC)."""
    if expires_at is None:
        return True

    current = now or datetime.now(UTC)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return expires_at <= current
