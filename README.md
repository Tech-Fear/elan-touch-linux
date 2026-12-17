# ELAN Touch for Linux

**Experimental Linux fingerprint service for the ELAN `04f3:0c4f` USB reader**

Some laptops with this 80 × 80 sensor let you enroll a finger, then return `verify-no-match` when you use the same finger. Others stop earlier with `Calibration failed!`. This repository contains two independent pieces of work for those two symptoms. The service targets supported Linux systems that can provide its dependencies and service configuration. CachyOS was the local development environment.

| What you see | What to look at | What changes |
| --- | --- | --- |
| Enrollment succeeds, but verification repeatedly fails | [Touch service](#how-the-touch-service-works) | Uses a press-and-hold matcher for small, partial prints through a replacement fprintd-compatible service. |
| The native ELAN driver times out waiting for calibration | [libfprint patch](native/README.md) | Allows this USB model more time to finish calibration. The stock swipe matcher and its acceptance threshold stay the same. |
| You want to know whether your laptop is a candidate | [Reader check](#check-your-reader) | Reads the USB IDs locally. No fingerprint or administrator access is needed. |

> [!WARNING]
> This is a source preview for developers and testers. Keep a working password login and recovery session available. The portable service still needs independent hardware and security review. There is no automatic installer, PAM modification or template migration.

## Check your reader

From the repository root on Linux, run the following as your regular user. The checker uses only the Python standard library.

```sh
python3 check_reader.py
```

For a compatible USB ID, the output looks like this.

```text
04f3:0c4f touch candidate. Allowed firmware 0x0161, 0x0165
Actual firmware, geometry and matching remain untested.
```

Use `python3 check_reader.py --json` for machine-readable results. The checker reads vendor and product IDs from sysfs. It never opens a USB device or reads serial numbers. A zero exit code means it found exactly one touch candidate.

### Hardware coverage

The inventory recognizes **61 USB IDs** from the [libfprint v1.94.100 ELAN table](https://gitlab.freedesktop.org/libfprint/libfprint/-/blob/v1.94.100/libfprint/drivers/elan.h). **Only one USB ID is eligible for this touch matcher.**

| USB ID | Firmware | Evidence |
| --- | --- | --- |
| `04f3:0c4f` | `0x0165` | A local predecessor ran on one CachyOS laptop. The portable version has mock coverage. |
| `04f3:0c4f` | `0x0161` | [Upstream hardware report](docs/FINDINGS.md) and local mock coverage. |
| Other IDs listed as `libfprint-elan-only` | Any | Detected for information. Use the distribution driver. |

The service checks for a single candidate, an allowed firmware revision and 80 × 80 geometry before activation. Unknown firmware, a different sensor size or multiple candidates stop the operation. SPI and match-on-chip devices are outside this project. See [adding a reader](docs/PROFILES.md) for the evidence a new profile needs.

## How the touch service works

The standard [fprint stack](https://fprint.freedesktop.org/) uses `libfprint` to talk to the reader and `fprintd` to serve desktop clients over D-Bus. The native ELAN driver assembles swipe frames into a larger image. A small square sensor may capture too few distinct features for that approach.

This fork builds on [mmhanda/elan-touch](https://github.com/mmhanda/elan-touch). Its service talks directly to USB and exposes the `net.reactivated.Fprint` D-Bus interface. It uses the upstream partial-print matcher to compare several enrolled views with a stationary touch. The service and stock fprintd compete for the same bus name and reader, so they must be tested separately. The service does not require the native patch.

### What changed from upstream

| Area | Changes in this fork |
| --- | --- |
| Reader selection | One [profile table](elantouch/profiles.py) governs device eligibility and firmware checks. The example udev rule provides a stable device alias across USB renumbering. |
| Authorization | The [daemon](elantouch/daemon.py) requires explicit PolicyKit approval for verification, enrollment and deletion. It checks the caller's account and discards stale operations after cancellation or disconnect. |
| Storage | [Templates and calibration data](elantouch/store.py) use AES-256-GCM with a per-installation systemd credential. Each encrypted file is bound to its relative storage path. |
| First use | [Calibration](elantouch/first_run.py) collects 40 settled touches in a fresh state directory. It checks correction maps before saving and leaves fingerprint enrollment to a separate step. |
| Service packaging | The [example unit](packaging/fprintd.service) restricts device access and loads an encrypted credential. The upstream installer, PAM scripts, automatic unlock helper and raw capture tools are excluded. |
| Testing | Offline checks cover USB selection, authorization decisions, cancellation, encrypted storage, calibration and a private D-Bus session. |

The matching algorithm is upstream work. This fork retains its default matching threshold. Service integration, credential provisioning and recovery requirements are documented in the [maintainer checklist](docs/INTEGRATION.md).

## Native libfprint patch

[Download the patch](native/0001-elan-calibration-0c4f.patch) or follow the [build and replay instructions](native/README.md). The change is confined to `libfprint/drivers/elan.h`. It raises the calibration retry budget for `04f3:0c4f` from 10 to 100 at the existing 50 ms polling interval. Other models retain their existing limits.

In a simulated replay, 40 busy replies followed by ready caused the original driver to time out. The patched driver completed the capture. A sequence of 105 busy replies still timed out. The fixture uses another ELAN model's image data, so these results measure the polling behavior only. Native touch matching remains separate work.

## Run the offline tests

Use Python 3.11 or newer with NumPy, OpenCV, PyUSB, cryptography, dbus-python, PyGObject with GLib and `dbus-run-session`. The local development environment used Python 3.14 on CachyOS.

```sh
bash tests/run.sh
```

Run without sudo. The suite uses synthetic arrays, temporary credentials and a private D-Bus session. It requires no reader, modifies no PAM files and starts no system service. The native driver has a [separate regression test](native/test_calibration.py).

## Security and contributions

False-accept rates and spoof resistance have not been established. The cooldown resets when the process restarts. Losing the credential can make saved data unreadable. Keep a separate password recovery path.

For compatibility reports, include the USB ID, distribution, package versions, known firmware revision and the stage that failed. **Never attach fingerprints, calibration files, credentials, serial numbers or unredacted logs.** Follow [SECURITY.md](SECURITY.md) for private reporting.

## Credits and license

Based on [mmhanda/elan-touch at caf1996](https://github.com/mmhanda/elan-touch/tree/caf1996cb80bc84a5f360f26f39615a7ffbb74ac). The upstream project credits Igor Filatov and Sébastien Béchet for libfprint's ELAN USB protocol work. This fork follows the upstream [LGPL-2.1-or-later license](LICENSE). The native patch is a proposal for review by the libfprint maintainers.
