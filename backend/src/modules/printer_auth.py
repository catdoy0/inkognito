import hashlib
import secrets


def generate_device_token() -> str:
    """Return a high-entropy bearer token for a printer device."""
    return secrets.token_urlsafe(32)


def hash_device_token(token: str) -> str:
    """Return the SHA-256 digest stored for a printer device token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
