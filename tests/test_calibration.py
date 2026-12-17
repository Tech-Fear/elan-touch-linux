"""Run the calibration workflow against synthetic correction maps only."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import numpy as np
from elantouch import first_run as fr, store

pixels = np.ones((80, 80), dtype=np.float32)
with TemporaryDirectory() as tmp, patch.object(fr, "CalibrationEngine") as fake:
    root = Path(tmp)
    state = root / "state"
    state.mkdir(mode=0o700)
    store.ROOT, store.SENSOR, store.USERS = map(str, [state, state/"sensor", state/"users"])
    os.environ["CREDENTIALS_DIRECTORY"] = tmp
    (root / "elan-key").write_bytes(os.urandom(32))
    engine = fake.return_value.__enter__.return_value
    engine.sensor.firmware = 0x0165
    engine.touch.return_value = (fr.Touch.OK, pixels)
    engine.cal.background = pixels
    with patch.object(fr.calibrate, "build_maps", return_value=(pixels, pixels, pixels)), \
         patch.object(fr.calibrate, "residual_identity_correlation") as score, patch("builtins.print"):
        score.return_value = float("nan")
        try:
            fr.run()
        except fr.SensorError:
            pass
        else:
            raise AssertionError("invalid calibration accepted")
        assert not any(state.iterdir())
        score.return_value = 0.01
        fr.run()
        assert engine.touch.call_count == 80
        assert store.Calibration.load().ready and not Path(store.USERS).exists()
        try:
            fr.run()
        except SystemExit:
            pass
        else:
            raise AssertionError("repeated calibration accepted")
        assert fake.call_count == 2
print("Synthetic calibration, invalid data rejection and existing-state protection passed")
