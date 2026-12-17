"""Test process with a private bus, an empty store and no USB access."""
import os
from pathlib import Path
from unittest.mock import patch
from elantouch import daemon, store

address = os.environ["DBUS_SESSION_BUS_ADDRESS"]
if (os.geteuid() == 0 or not address.startswith("unix:path=/tmp/")
        or os.environ.get("DBUS_SYSTEM_BUS_ADDRESS") != address):
    raise SystemExit("Use tests/run.sh as an unprivileged user")
root = Path(os.environ["CREDENTIALS_DIRECTORY"]) / "empty"
root.mkdir(mode=0o700)
store.ROOT = str(root)
store.USERS = str(root / "users")
store.SENSOR = str(root / "sensor")
with patch("usb.core.find", side_effect=AssertionError("USB disabled during tests")):
    daemon.main()
