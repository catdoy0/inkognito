"""Register kiosk feature modules on the shared app."""

from .app import app
from .features import scanning, testing

app.include(testing.register)
app.include(scanning.register)
