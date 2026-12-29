import os

from dotenv import load_dotenv

load_dotenv()

DEVICE_URI = os.getenv("PRINTER_DEVICE_URI")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8080")

DEVICE_TOKEN = os.getenv("DEVICE_TOKEN") or os.getenv("DEVICE_TOKEN_HASH")
CAMERA_DEVICE_URI = os.getenv("CAMERA_DEVICE_URI", "/dev/video0")
CAMERA_WIDTH = int(os.getenv("CAMERA_WIDTH", "640"))
CAMERA_HEIGHT = int(os.getenv("CAMERA_HEIGHT", "480"))
SCAN_INTERVAL_SECONDS = float(os.getenv("SCAN_INTERVAL_SECONDS", "0.5"))
TEST_RETRY_SECONDS = float(os.getenv("TEST_RETRY_SECONDS", "5.0"))
PRINT_JOB_TIMEOUT_SECONDS = float(os.getenv("PRINT_JOB_TIMEOUT_SECONDS", "300.0"))

SKIP_PRINTER = os.getenv("SKIP_PRINTER", "false").lower() in ("true", "1", "yes")
SKIP_CAMERA = os.getenv("SKIP_CAMERA", "false").lower() in ("true", "1", "yes")
