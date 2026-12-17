#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if (( EUID == 0 )); then echo 'Run the tests without sudo.' >&2; exit 1; fi
umask 077
unset PYTHONOPTIMIZE PYTHONHOME CREDENTIALS_DIRECTORY DBUS_SYSTEM_BUS_ADDRESS DBUS_SESSION_BUS_ADDRESS
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD" OPENBLAS_NUM_THREADS=1
python3 -P -c 'import elantouch, pathlib; assert pathlib.Path(elantouch.__file__).parent == pathlib.Path.cwd() / "elantouch"'
python3 -P tests/test_policy.py
python3 -P tests/security_checks.py
python3 -P tests/test_portability.py
python3 -P tests/test_calibration.py
dbus-run-session -- python3 -P tests/check_bus.py
