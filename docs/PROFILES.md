# Adding an ELAN reader

`elantouch/profiles.py` separates the read-only list of ELAN USB IDs from the allowlist used for opening a device. Only the latter can grant a candidate access to this implementation. The rule in `packaging/` must match the allowlist exactly. The test suite checks this.

1. Start with `python3 check_reader.py --json`. Share the USB ID and software versions. Keep biometric data and device serial numbers private.
2. Confirm the hardware family and wire protocol from public vendor or libfprint documentation. A similar model name, shared vendor ID or identical dimensions are insufficient. Never add a wildcard USB rule.
3. For the same wire protocol, document evidence for the USB ID, firmware and geometry before adding a profile. A different transport or sensor shape needs its own implementation and matcher validation.
4. Regenerate and review the example rule with `python3 -c 'from elantouch.profiles import rules; print(rules(), end="")'`. Update the inventory, eligibility and negative tests as appropriate. Check failure paths before activation, unknown firmware, duplicate devices and cleanup.
5. Validate on hardware using an isolated setup with independent password recovery. Collect only aggregate results with consent. Report calibration, same-finger performance, different-finger trials, device removal and reboot behavior separately. Do not lower matching thresholds to add compatibility.

The current design supports one reader and one per-device calibration store. Moving to another physical reader requires its own calibration. Matching by USB ID alone cannot distinguish two units of the same model.
