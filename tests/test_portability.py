"""Read-only USB classification, device gating and service packaging tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch, call
from check_reader import inventory
from elantouch import profiles, sensor

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "interface").mkdir()
    for i, (vid, pid) in enumerate([("04f3", "1234"), ("04f3", "0C4F"),
                                     ("04f3", "0c58"), ("1234", "0c4f")]):
        device = root / str(i)
        device.mkdir()
        (device / "idVendor").write_text(vid + "\n")
        (device / "idProduct").write_text(pid + "\n")
    result = inventory(root)
    assert result == [
        dict(usb_id="04f3:0c4f", status="touch-candidate",
             accepted_firmware=["0x0161", "0x0165"]),
        dict(usb_id="04f3:0c58", status="libfprint-elan-only"),
    ]
assert len(profiles.NATIVE_IDS) == 61
assert len(profiles.TOUCH) == len(profiles.BY_ID)
rule = Path("packaging/70-elan-fingerprint.rules").read_text()
unit = Path("packaging/fprintd.service").read_text()
assert rule == profiles.rules()
assert 'DeviceAllow=/dev/elan-fingerprint rw' in unit
assert 'DevicePolicy=closed' in unit
assert '/dev/bus/usb/' not in unit
print("USB inventory and service packaging passed")


def simulate(count=1, firmware=b"\x01\x65", dimensions=b"O\0O\0", kernel=False, ok=False):
    device = Mock()
    device.is_kernel_driver_active.return_value = kernel
    reader = sensor.Sensor()
    with patch.object(sensor.usb.core, "find", return_value=[device] * count) as find, \
            patch.object(sensor.usb.util, "claim_interface") as claim, \
            patch.object(sensor.usb.util, "release_interface") as release, \
            patch.object(sensor.usb.util, "dispose_resources") as dispose, \
            patch.object(reader, "_drain"), patch.object(reader, "_cmd") as cmd:
        cmd.side_effect = [firmware, dimensions, b"OK", b"", b""]
        try:
            reader.open()
        except sensor.SensorError:
            assert not ok
        else:
            assert ok
            reader.close()
        assert reader.dev is None
        find.assert_called_once_with(find_all=True, idVendor=0x04f3, idProduct=0x0c4f)
        assert claim.called == release.called == (count == 1 and not kernel)
        assert dispose.called == (count == 1)
        assert (call(sensor.CMD_ACTIVATE, 2) in cmd.call_args_list) == ok
        device.detach_kernel_driver.assert_not_called()
        if count != 1 or kernel:
            device.set_configuration.assert_not_called()


simulate(ok=True)
simulate(firmware=b"\x01\x61", ok=True)
simulate(firmware=b"\x01\x60")
simulate(dimensions=b"\x5f\0\x5f\0")
simulate(firmware=b"")
simulate(dimensions=b"")
simulate(count=0)
simulate(count=2)
simulate(kernel=True)
print("Mocked profile selection, firmware, geometry, ownership and cleanup passed")
