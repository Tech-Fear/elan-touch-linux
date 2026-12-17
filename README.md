# ELAN Touch for CachyOS

**Experimental source preview · USB 04f3:0c4f · 80 × 80 sensor**

If enrollment succeeds but the same finger keeps returning `verify-no-match`, first check your USB ID. This project uses the touch matcher from [mmhanda/elan-touch](https://github.com/mmhanda/elan-touch) through an alternative implementation of the fprintd D-Bus service. It leaves the kernel and libfprint source unchanged.

**Keep password access available.** This fork has no automatic installer or PAM changes. It is intended for review by developers and distribution maintainers. Do not replace a working authentication service with this preview.

## Check your hardware

From the repository root, run as your regular user on Linux.

```sh
python3 check_reader.py
```

This reads USB vendor and product IDs from sysfs. It does not open the device, capture a fingerprint, print serial numbers or change the system. A match identifies a candidate device. The portable calibration code currently accepts only firmware `0x0165`. Other ELAN products and multiple matching readers are outside this preview.

## What this fork changes

| Area | Behavior |
| --- | --- |
| Device access | The example udev rule creates a stable device alias without a laptop-specific USB port or bus number. |
| Storage | Templates and calibration files use AES-256-GCM with a per-installation systemd credential and path-bound associated data. |
| Authorization | The service requires explicit policy approval for verification, enrollment and deletion and discards stale operations. |
| Calibration | An interactive helper checks 40 settled touches and requires a fresh state directory. It creates no user enrollment. |
| Desktop integration | The upstream installer, automatic unlock helper, PAM scripts and raw data collection tools are excluded from this preview. |

## Test without a reader

The offline suite runs as an ordinary user. It needs Python 3.11 or newer, NumPy, OpenCV, PyUSB, cryptography, dbus-python, PyGObject with GLib and `dbus-run-session`. The development system used Python 3.14 on CachyOS.

```sh
bash tests/run.sh
```

The tests use synthetic arrays, temporary keys and a private D-Bus session. They do not start a system service, use USB or modify PAM. See the [integration checklist](docs/INTEGRATION.md) for packaging checks and remaining hardware tests.

## Evidence and limits

A local predecessor ran on one CachyOS machine with firmware `0x0165`. The original trial included a small same-person comparison. The portable helper and generalized USB rule have only had offline checks so far. No population false-accept rate or resistance to spoofing has been established. The upstream [research notes](docs/FINDINGS.md) describe a separate machine and earlier software.

See [security and reporting](SECURITY.md) before sharing logs or testing with real fingerprints.

## Origin and license

Based on [mmhanda/elan-touch at caf1996](https://github.com/mmhanda/elan-touch/tree/caf1996cb80bc84a5f360f26f39615a7ffbb74ac). The touch matcher is upstream work. The original project credits Igor Filatov and Sébastien Béchet for libfprint's ELAN USB protocol work. This fork is distributed under [LGPL-2.1-or-later](LICENSE), following upstream. Changes for this preview are dated 2026-12-17.
