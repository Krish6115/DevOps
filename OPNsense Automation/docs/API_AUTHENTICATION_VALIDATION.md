# API Authentication Validation

Date: 2026-09-01
Target: OPNsense CE 26.7 at `https://192.168.1.1`
Mode: authenticated read-only, dry-run

## Result

PASS.

Credentials were loaded from Windows User environment variables into the current process for this run. Secret values were not printed, logged, or stored in source.

## Verified

- `config.ini` keeps credentials as `env:` references.
- `[api] enabled = true`.
- `[api] read_only = true`.
- `[automation] dry_run = true`.
- Authenticated GET requests return HTTP 200 on the primary discovery endpoints.
- Non-GET API methods are blocked by `ReadOnlyModeError` while read-only mode is enabled.

## Test Result

`py -m unittest discover -s tests -v`: PASS, 11 tests.

## Firewall Safety

No firewall writes were performed.
