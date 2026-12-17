"""Shared eligibility for USB discovery, capture and packaging. No USB access here."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    vid: int
    pid: int
    firmware: tuple[int, ...]
    dimensions: tuple[int, int] = (80, 80)

    @property
    def usb_id(self):
        return f"{self.vid:04x}:{self.pid:04x}"

    def accepts(self, version, size):
        return version in self.firmware and size == self.dimensions == (80, 80)


# Only the 0c4f wire protocol and 80x80 matcher are implemented.
# Firmware 0161 is documented by mmhanda/elan-touch. 0165 is the local pilot.
TOUCH = (Profile(0x04f3, 0x0c4f, (0x0161, 0x0165)),)
BY_ID = {p.usb_id: p for p in TOUCH}

# Read-only inventory from the ELAN driver table in libfprint v1.94.100.
# Inclusion here does not authorize any USB access by this project.
NATIVE_IDS = frozenset(
    f"04f3:{pid:04x}" for pid in (
        0x0903, 0x0907, *range(0x0c01, 0x0c34), 0x0c3d, 0x0c42,
        0x0c4b, 0x0c4d, 0x0c4f, 0x0c58, 0x0c63, 0x0c6e
    )
)


def rules():
    return "".join(
        'SUBSYSTEM=="usb", ENV{DEVTYPE}=="usb_device", '
        f'ATTR{{idVendor}}=="{p.vid:04x}", ATTR{{idProduct}}=="{p.pid:04x}", '
        'SYMLINK+="elan-fingerprint", TAG+="systemd", '
        'ENV{SYSTEMD_ALIAS}="/dev/elan-fingerprint"\n'
        for p in TOUCH
    )
