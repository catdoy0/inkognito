import os

from dotenv import load_dotenv

load_dotenv()

DEVICE_URI=os.getenv("DEVICE_URI")
BACKEND_URL=os.getenv("BACKEND_URL", "http://localhost:8080")
