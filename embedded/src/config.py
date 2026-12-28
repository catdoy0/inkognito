import os

from dotenv import load_dotenv

load_dotenv()

DEVICE_URI = os.getenv("PRINTER_DEVICE_URI")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8080")

DEVICE_TOKEN_HASH = os.getenv("DEVICE_TOKEN_HASH")
CAMERA_DEVICE_URI = os.getenv("CAMERA_DEVICE_URI", "/dev/video0")

SKIP_PRINTER = os.getenv("SKIP_PRINTER", "false").lower() in ("true", "1", "yes")
SKIP_CAMERA = os.getenv("SKIP_CAMERA", "false").lower() in ("true", "1", "yes")
