"""Exercise the compiled libfprint state machine with simulated status delays.

Use the upstream 0c26 recording as a timing fixture. Only identity fields
and calibration reply counts change. No 0c4f image or matcher is tested.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def replay(source, library, pid, busy_count, expect_timeout):
    fixture = source / "tests/elan"
    device = (fixture / "device").read_text()
    if "F304260C" not in device or "PRODUCT=4f3/c26/" not in device:
        raise ValueError("Unexpected upstream USB fixture")
    device = (device.replace("F304260C", "F304" + pid.to_bytes(2, "little").hex().upper())
              .replace("0c26", f"{pid:04x}").replace("4f3/c26/", f"4f3/{pid:x}/"))
    trace = (fixture / "capture.ioctl").read_text()
    start = trace.index("USBDEVFS_REAPURBNDELAY", trace.index("# And query the status"))
    end = trace.index("# Then the background", start)
    statuses = trace[start:end].splitlines(keepends=True)
    busy, done = "".join(statuses[:2]), "".join(statuses[-2:])
    if not busy.endswith(" 01\n") or not done.endswith(" 03\n"):
        raise ValueError("Unexpected calibration reply format")
    trace = trace[:start] + busy * busy_count + done + trace[end:]
    env = dict(os.environ, FP_DRIVERS_ALLOWLIST="elan", FP_DEVICE_EMULATION="1",
               G_MESSAGES_DEBUG="all")
    for key in ("GI_TYPELIB_PATH", "LD_LIBRARY_PATH"):
        env[key] = os.pathsep.join(filter(None, (str(library), env.get(key))))
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)
        (target / "device").write_text(device)
        (target / "capture.ioctl").write_text(trace)
        shutil.copyfile(fixture / "capture.png", target / "capture.png")
        proc = subprocess.run([sys.executable, source / "tests/umockdev-test.py",
                               target, "--test", "capture"], env=env, timeout=25,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    failed_calibration = "calibration failed" in proc.stdout.lower()
    if (expect_timeout and not (proc.returncode and failed_calibration)) or (
            not expect_timeout and (proc.returncode or failed_calibration)):
        raise RuntimeError(proc.stdout[-1400:])
    print(f"04f3:{pid:04x} with {busy_count} busy replies -> "
          + ("bounded timeout" if expect_timeout else "capture matched fixture"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("build", type=Path)
    parser.add_argument("--baseline", action="store_true", help="Expect pre-patch behavior")
    args = parser.parse_args()
    lib = args.build.resolve() / "libfprint"
    if not all((lib / name).is_file() for name in ("FPrint-2.0.typelib", "libfprint-2.so.2")):
        parser.error("Use a completed libfprint build with introspection")
    if not shutil.which("umockdev-run"):
        parser.error("umockdev-run is required")
    for product, count, timeout in [(0x0c26, 12, True), (0x0c58, 12, False),
                                    (0x0c58, 40, True), (0x0c4f, 40, args.baseline),
                                    (0x0c4f, 105, True)]:
        replay(args.source.resolve(), lib, product, count, timeout)
