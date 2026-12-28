"""Register kiosk feature modules on the shared app."""

from .app import app
from .features import scanning, testing, verifying

app.include(testing.register)
app.include(scanning.register)
app.include(verifying.register)
