"""Synthetic USB enumeration and paths for the packaged unit."""
from pathlib import Path
from tempfile import TemporaryDirectory
from check_reader import readers

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "interface").mkdir()
    for i, product in enumerate(("1234", "0C4F", "0c4f")):
        device = root / str(i)
        device.mkdir()
        (device / "idVendor").write_text("04f3\n")
        (device / "idProduct").write_text(product + "\n")
        assert readers(root) == i
rule = Path("packaging/70-elan-fingerprint.rules").read_text()
unit = Path("packaging/fprintd.service").read_text()
assert 'KERNEL==' not in rule and 'idProduct}=="0c4f"' in rule
assert 'SYMLINK+="elan-fingerprint"' in rule
assert 'DeviceAllow=/dev/elan-fingerprint rw' in unit
assert 'DevicePolicy=closed' in unit
assert '/dev/bus/usb/' not in unit
print("USB detection and portable service paths passed")
