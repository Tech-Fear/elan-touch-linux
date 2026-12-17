# Native libfprint calibration patch

[0001-elan-calibration-0c4f.patch](0001-elan-calibration-0c4f.patch) applies to libfprint v1.94.100 and development commit `e7d5dff00aec813df43ed8d13dcd5b5e6ee1ca9b`. It changes the ELAN driver's retry budget for 04f3:0c4f from 10 to 100. The poll delay remains 50 ms, so the budget allows roughly five seconds of waiting. Transfers take additional time. Other IDs keep their existing budgets. The firmware must still report busy and then ready.

The [upstream timing report](https://github.com/mmhanda/elan-touch/blob/caf1996cb80bc84a5f360f26f39615a7ffbb74ac/docs/libfprint-calibration-bug.md) covers firmware 0x0161. The original one-line patch predates the per-model retry macro in this release.

## Reproduce without installing

Use a clean checkout of the indicated revision, normal libfprint development dependencies, Meson, Ninja, GObject introspection, Python GI, Pycairo and umockdev. Run from this directory. Use a new scratch directory for each run. No system packages or login settings are changed by these commands.

```sh
set -eu
work=$(mktemp -d)
git clone --depth 1 --branch v1.94.100 https://gitlab.freedesktop.org/libfprint/libfprint.git "$work/src"
build_elan() {
    meson setup "$work/$1" "$work/src" -Ddrivers=elan -Ddoc=false -Dintrospection=true -Dinstalled-tests=false -Dudev_rules=disabled -Dudev_hwdb=disabled
    meson compile -C "$work/$1"
    meson test -C "$work/$1" --print-errorlogs elan elan-cobo
}
build_elan before
python3 test_calibration.py "$work/src" "$work/before" --baseline
git -C "$work/src" apply --check "$PWD/0001-elan-calibration-0c4f.patch"
git -C "$work/src" apply "$PWD/0001-elan-calibration-0c4f.patch"
build_elan after
python3 test_calibration.py "$work/src" "$work/after"
```

## Regression results

The test reuses libfprint's existing 0c26 capture fixture. It changes the USB product ID and length of the busy sequence in a temporary copy. The simulated 0c4f still has the fixture's original frame geometry and pixels. This tests model selection and polling only. No personal fingerprint or hardware access is needed.

| Simulated ID | Busy replies | Before | After |
| --- | ---: | --- | --- |
| 0c26 | 12 | Timeout | Timeout |
| 0c58 | 12 | Capture | Capture |
| 0c58 | 40 | Timeout | Timeout |
| 0c4f | 40 | Timeout | Capture |
| 0c4f | 105 | Timeout | Timeout |

## What remains for native touch matching

The [fprint architecture](https://fprint.freedesktop.org/) separates the hardware library from the D-Bus service. The current native ELAN driver assembles swipe images and uses the standard minutiae matcher. This patch changes neither the capture algorithm nor the acceptance threshold. It cannot make the native stack recognize an 80 × 80 partial print reliably by itself.

The Python service has a separate calibration workflow and touch matcher. A native implementation needs a press-mode capture path, per-device calibration, compatible print serialization, cancellation handling, and independent validation of both genuine matches and false accepts. Existing encrypted templates are private to the alternative service. Never copy those into libfprint or assume they can be migrated.

## Local build coverage

On 17 December 2026 the development checkout passed all 132 tests with `-Ddrivers=all` and three test workers. An earlier default-driver run had a timeout in the unrelated Egis replay, which passed in the all-driver run. The v1.94.100 ELAN-only build also passed the two upstream ELAN capture replays. None of these results measures real 0c4f fingerprint recognition.
