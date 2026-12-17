"""Check Linux USB IDs locally without opening devices or reading serial numbers."""
import argparse
import json
from pathlib import Path
import sys

from elantouch.profiles import BY_ID, NATIVE_IDS


def inventory(root=Path("/sys/bus/usb/devices")):
    result = []
    for entry in root.iterdir():
        try:
            vendor = (entry / "idVendor").read_text().strip().lower()
            if vendor != "04f3":
                continue
            product = (entry / "idProduct").read_text().strip().lower()
        except FileNotFoundError:
            continue
        usb_id = vendor + ":" + product
        profile = BY_ID.get(usb_id)
        if profile:
            result.append(dict(usb_id=usb_id, status="touch-candidate",
                               accepted_firmware=[f"0x{x:04x}" for x in profile.firmware]))
        elif usb_id in NATIVE_IDS:
            result.append(dict(usb_id=usb_id, status="libfprint-elan-only"))
    return sorted(result, key=lambda x: x["usb_id"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--json", action="store_true", help="Output only compatibility fields")
    args = cli.parse_args()
    try:
        devices = inventory()
    except OSError:
        sys.exit("Cannot read the Linux USB device list.")
    count = sum(d["status"] == "touch-candidate" for d in devices)
    if args.json:
        print(json.dumps({"devices": devices, "single_candidate": count == 1}))
    else:
        for d in devices:
            if d["status"] == "touch-candidate":
                print(d["usb_id"], "touch candidate. Allowed firmware",
                      ", ".join(d["accepted_firmware"]))
            else:
                print(d["usb_id"], "listed by libfprint's elan driver. Use the distribution driver.")
        if count == 1:
            print("Actual firmware, geometry and matching remain untested.")
        elif not count:
            print("No supported touch candidate detected.")
        else:
            print("Multiple touch candidates. Device selection refused.")
    return 0 if count == 1 else 1


if __name__ == "__main__":
    sys.exit(main())
