import os
from decimal import Decimal
from enum import Enum
from pathlib import Path

from dotenv import load_dotenv

_config_file = Path(__file__).resolve()
_env_search_dirs = (_config_file.parent, *_config_file.parents)
env_path = next(
    (
        directory / ".env"
        for directory in dict.fromkeys(_env_search_dirs)
        if (directory / ".env").is_file()
    ),
    None,
)
if env_path is not None:
    load_dotenv(dotenv_path=env_path)


class DatabaseKind(str, Enum):
    POSTGRES = "postgres"
    SQLITE = "sqlite"
    UNKNOWN = "unknown"


def detect_database(url: str | None) -> DatabaseKind:
    """Classify a DATABASE_URL by its scheme prefix."""
    if not url:
        return DatabaseKind.UNKNOWN

    scheme = url.split("://", 1)[0].lower()

    match scheme:
        case "postgres" | "postgresql" | "postgresql+psycopg" | "postgresql+asyncpg":
            return DatabaseKind.POSTGRES
        case "sqlite" | "sqlite+aiosqlite":
            return DatabaseKind.SQLITE
        case _:
            return DatabaseKind.UNKNOWN


def normalize_database_url(url: str | None) -> str | None:
    """Rewrite driver-specific URLs to the driver this app actually uses."""
    kind = detect_database(url)

    match kind:
        case DatabaseKind.POSTGRES:
            # bare postgresql:// → postgresql+psycopg:// (psycopg3)
            assert url is not None
            if url.startswith(("postgresql://", "postgres://")):
                return url.replace("postgres://", "postgresql+psycopg://", 1) \
                          .replace("postgresql://", "postgresql+psycopg://", 1)
            return url
        case DatabaseKind.SQLITE:
            return url
        case _:
            return url


DATABASE_URL = normalize_database_url(os.getenv("DATABASE_URL"))
DATABASE_KIND = detect_database(DATABASE_URL)

# if DATABASE_URL and DATABASE_URL.startswith("postgresql://"):
#     DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

JWT_SECRET = os.getenv("JWT_SECRET", "super-secret-key")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

PAYMONGO_SECRET_KEY = os.getenv("PAYMONGO_SECRET_KEY") or os.getenv("PAYMONGO_SK_TEST")
PAYMONGO_MODE = os.getenv("PAYMONGO_MODE", "test").lower()
PAYMONGO_API_BASE= os.getenv("PAYMONGO_API_BASE", "https://api.paymongo.com/v1")

PAYMONGO_RETURN_URL= os.getenv("PAYMONGO_RETURN_URL", "http://localhost:5173/dashboard/top-up")
PAYMONGO_WEBHOOK_SECRET = os.getenv("PAYMONGO_WEBHOOK_SECRET")

TURNSTILE_SECRET_KEY = os.getenv("TURNSTILE_SECRET_KEY")

APP_ENV = os.getenv("APP_ENV", "production").strip().lower()
IS_DEVELOPMENT = APP_ENV == "development"

PRICING_DPI = int(os.getenv("PRICING_DPI", "67"))
PRICING_MAX_PAGES = int(os.getenv("PRICING_MAX_PAGES", "20"))

# (min_coverage, max_coverage, B&W price per page, color price per page)
DEFAULT_PRICE_BANDS = (
    (Decimal(0), Decimal(3), 400, 600),
    (Decimal(3), Decimal(5), 500, 700),
    (Decimal(5), Decimal(10), 600, 1000),
    (Decimal(10), Decimal(25), 800, 1500),
    (Decimal(25), Decimal(50), 1200, 2000),
    (Decimal(50), Decimal(75), 1600, 2500),
    (Decimal(75), None, 2000, 3000),
)
MAX_IMAGE_PIXELS = 50_000_000

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
MAX_PRINT_REQUEST_SIZE_BYTES = 25 * 1024 * 1024
# Leave headroom for multipart boundaries and form fields around one file.
MAX_REQUEST_BODY_SIZE_BYTES = MAX_FILE_SIZE_BYTES + 2 * 1024 * 1024

_BACKEND_DIR = Path(__file__).resolve().parents[1]
_storage_dir_env = os.getenv("FILE_STORAGE_DIR", "uploads").strip() or "uploads"
_storage_dir = Path(_storage_dir_env).expanduser()
if not _storage_dir.is_absolute():
    _storage_dir = _BACKEND_DIR / _storage_dir
FILE_STORAGE_DIR = _storage_dir.resolve()

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
    # "http://localhost:3000"
]

ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7


AUTH_COOKIE_OPTIONS = {
    "httponly": True,
    "secure": True,
    "samesite": "none",
}


def validate_config():
    if APP_ENV not in {"development", "production"}:
        raise RuntimeError("APP_ENV must be 'development' or 'production'")
    if PRICING_DPI <= 0:
        raise RuntimeError("PRICING_DPI must be a positive integer")
    if PRICING_MAX_PAGES <= 0:
        raise RuntimeError("PRICING_MAX_PAGES must be a positive integer")

    required = {
        "DATABASE_URL": DATABASE_URL,
        # "JWT_SECRET": JWT_SECRET,
        # "PAYMONGO_SECRET_KEY": PAYMONGO_SECRET_KEY,
        # "PAYMONGO_WEBHOOK_SECRET": PAYMONGO_WEBHOOK_SECRET,
    }
    if JWT_SECRET == "super-secret-key":
        print("WARNING: Using default JWT_SECRET")

    missing = []

    for name, value in required.items():
        if not value:
            missing.append(name)

    if missing:
        raise RuntimeError(
            "Missing required environment variables: "
            + ", ".join(missing)
        )

    expected_prefix = "sk_live_" if PAYMONGO_MODE == "live" else "sk_test_"
    if PAYMONGO_MODE not in {"test", "live"}:
        raise RuntimeError("PAYMONGO_MODE must be 'test' or 'live'")
    if not (PAYMONGO_SECRET_KEY or "").startswith(expected_prefix):
        raise RuntimeError(
            f"PAYMONGO_SECRET_KEY must start with {expected_prefix!r} for PAYMONGO_MODE={PAYMONGO_MODE!r}"
        )
