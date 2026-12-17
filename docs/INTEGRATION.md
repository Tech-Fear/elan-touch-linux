# Maintainer checklist

This is an integration contract for a review build. The source preview has no unattended installation or migration path. Never run code as root from a user-writable checkout.

## Offline checks

Run as a normal user from the repository root.

```sh
python3 check_reader.py
bash tests/run.sh
systemd-analyze verify packaging/fprintd.service
udevadm verify packaging/70-elan-fingerprint.rules
```

The last two commands require systemd and a udev release with a verify subcommand. They validate file syntax. They do not install anything or test device access.

## Packaging assumptions

1. Use a disposable test machine with a working password login and a separate recovery session. Keep a record of the original service, package versions, USB rules and any pre-existing overrides. Leave authentication policy unchanged.
2. Confirm a single matching reader with the offline checker. See [device profiles](PROFILES.md) for the eligibility and test process. The example rule matches the USB vendor and product ID only. The expected device link is `/dev/elan-fingerprint`. Check the link after reconnect, resume and reboot. Simultaneous readers would compete for one link.
3. The example unit expects a root-owned, non-user-writable package at `/usr/local/lib/elan-touch/elantouch`. The distribution must supply the fprintd D-Bus activation and PolicyKit definitions. Only one service can own `net.reactivated.Fprint`. Review activation and ownership before attempting a switch.
4. Provision a fresh 32-byte random secret for each installation. The unit expects a [systemd encrypted credential](https://man.archlinux.org/man/systemd-creds.1.en) named `elan-key`. The decrypted credential must contain exactly 32 binary bytes. Never use a shared example key. Review key recovery and TPM policy with the owner before collecting any data.
5. Prepare a private, empty `/var/lib/elan-touch` directory with mode 0700. There is no migration from other stores. Preserve pre-existing files and credentials. The example unit cannot be used to calibrate by itself.
6. For the initial hardware test, use an isolated interactive service with the same credential, state directory, USB restrictions and package path as the daemon. Keep other services away from the device. Its entry point is `python3 -B -s -P -m elantouch.first_run --calibrate-empty-store`. It needs a terminal and explicit confirmation. Alternate fingers and placements. Only touch after the prompt. An interrupted save may leave partial files. Preserve them privately for local recovery and do not overwrite the directory.
7. Only after calibration succeeds, evaluate the D-Bus service and standard fprintd clients in isolation. Verify your own enrolled and unenrolled fingers, cancellations, unavailable policy service, credential failure, disconnect, reboot and suspend. Check a fresh password login separately. Never infer successful matching from a list of enrolled fingers.

## Recovery plan

Keep the recovery session open. Stop the preview in the test environment and restore the exact saved distribution service, activation configuration and USB rules. Reload the affected managers and confirm the original service owns the bus and password access works before closing recovery. Retain encrypted state and its matching key privately until the owner decides how to dispose of them. This repository makes no changes to sudo, SDDM, console login or desktop locking.

## Before a user release

- Validate the new calibration flow, USB alias after renumbering and service sandbox on a clean installation.
- Test shutdown and resume, reconnect, service loss, password recovery and rollback with independent participants.
- Obtain an independent review of authorization, enrollment, cancellation, cooldowns and encrypted storage.
- Build and uninstall a distribution package safely before offering end-user installation instructions.
