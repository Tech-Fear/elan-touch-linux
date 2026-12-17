"""Calibrate one new, empty store. No enrollment or changes to PAM or the service."""
import os
from pathlib import Path
import sys

import numpy as np

from . import calibrate, store
from .engine import Engine, Touch
from .sensor import SensorError


class CalibrationEngine(Engine):
    """Keep preview frames in memory until the entire capture passes validation."""

    def _background(self):
        if self.sensor.finger(150):
            raise SensorError("Reader was covered during the empty reference")
        self.cal.background = np.mean([self.sensor.frame() for _ in range(3)], axis=0)
        print("Touch the reader and hold still.", flush=True)
        return self.cal.background


def collect(engine):
    if engine.sensor.firmware != 0x0165:
        raise SensorError("This calibration preview has only been prepared for firmware 0x0165")
    views = []
    for _ in range(80):
        print(f"{len(views)+1}/40  Lift your finger, then vary finger and placement.", flush=True)
        engine.wait_lift()
        status, view = engine.touch(timeout=45)
        if status == Touch.TIMEOUT:
            raise SensorError("Calibration timed out")
        if status == Touch.OK:
            views.append(view)
        if len(views) == 40:
            return views
    raise SensorError("Too few settled touches")


def validate(views):
    maps = calibrate.build_maps(views)
    if any(x.shape != (80, 80) or not np.isfinite(x).all() for x in maps) or np.any(maps[0] <= 0):
        raise SensorError("Invalid correction maps")
    residual = calibrate.residual_identity_correlation(views, *maps)
    if not np.isfinite(residual) or residual >= 0.1:
        raise SensorError("Calibration quality check failed")
    return maps


def run():
    root = Path(store.ROOT)
    if not root.is_dir() or root.is_symlink() or root.stat().st_mode & 0o077:
        raise SystemExit("Provide a private, empty service state directory")
    if any(root.iterdir()):
        raise SystemExit("Existing state preserved. Calibration requires an empty directory.")
    store._cipher()
    with CalibrationEngine(raw=True) as engine:
        maps = validate(collect(engine))
        background = engine.cal.background
    if background is None or background.shape != (80, 80) or not np.isfinite(background).all():
        raise SensorError("Invalid background")
    if any(root.iterdir()):
        raise SystemExit("State changed during calibration. Aborting.")
    # Exclusive creation prevents two first-run processes overwriting each other.
    Path(store.SENSOR).mkdir(mode=0o700)
    cal = store.Calibration()
    cal.save_background(background)
    cal.save_maps(*maps)
    if not store.Calibration.load().ready:
        raise SensorError("Could not read back calibration")
    print("Encrypted calibration saved. No finger enrolled.")


if __name__ == "__main__":
    if sys.argv[1:] != ["--calibrate-empty-store"] or not sys.stdin.isatty():
        sys.exit("See docs/INTEGRATION.md for the interactive calibration prerequisites.")
    if not os.environ.get("CREDENTIALS_DIRECTORY"):
        sys.exit("The service credential is required.")
    if input("Collect 40 calibration touches? Type CALIBRATE to proceed. ") == "CALIBRATE":
        run()
    else:
        sys.exit("Cancelled")
