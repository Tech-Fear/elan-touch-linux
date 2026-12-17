"""Read USB identifiers from Linux sysfs without opening the fingerprint reader."""
from pathlib import Path
import sys


def readers(root=Path("/sys/bus/usb/devices")):
    found = 0
    for entry in root.iterdir():
        try:
            vendor = (entry / "idVendor").read_text().strip().lower()
            product = (entry / "idProduct").read_text().strip().lower()
        except FileNotFoundError:
            continue
        if (vendor, product) == ("04f3", "0c4f"):
            found += 1
    return found


if __name__ == "__main__":
    try:
        count = readers()
    except OSError:
        sys.exit("Cannot read the Linux USB device list.")
    if count != 1:
        sys.exit(f"Found {count} matching devices. This preview requires one 04f3:0c4f reader.")
    print("One 04f3:0c4f device found. Firmware, geometry and matching remain untested.")
