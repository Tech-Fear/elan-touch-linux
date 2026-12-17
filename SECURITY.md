# Security and privacy

This experimental branch is for review. Fingerprint recognition is probabilistic. A few successful comparisons cannot establish a false-accept rate or prove spoof resistance. The cooldown lives in process memory and resets on service restart. Encryption protects stored files only while the key is protected. A privileged compromise of the running service or host is outside that protection.

## Report concerns privately

Use GitHub's **Report a vulnerability** option when available. If the repository has no private reporting channel, ask the maintainer for one without posting sensitive details. Coordinate upstream-impacting concerns privately with the original maintainers before public disclosure.

For ordinary compatibility reports, provide only the distribution, package versions, USB vendor and product IDs, firmware if known and a short description of the result. Redact any identifying details. Never submit scans, templates, calibration files, encrypted or plaintext credentials, machine IDs, serial numbers, account names, unreviewed logs or authentication configuration.

## Data boundaries

The reader check reads USB IDs. Offline tests generate ephemeral test keys and synthetic arrays. Real calibration and enrollment are separate deliberate operations. Real state belongs only on the owner's machine. Preserve a password recovery path and decide how to handle key loss before enrollment.
