# OPNsense Modules 14-20 Finalization

Date: 2026-09-11

| Module | Status | What Was Implemented | API Status | Tests | Remaining Work |
| --- | --- | --- | --- | --- | --- |
| 14 | DRY_RUN_READY | Monit/Watchdog planner from `watchdogservices` | LIVE_VERIFIED get/status | planner tests | Controlled Monit write/read-back |
| 15 | BLOCKED_DEPENDENCY | Dynamic DNS dependency detector | UNAVAILABLE live | blocker tests | Install/verify DDClient/Dynamic DNS API |
| 16 | BLOCKED_DEPENDENCY | WOL workbook planner and capability blocker | UNAVAILABLE live | blocker tests | Install/verify WOL API/capability |
| 17 | NOT_APPLICABLE | pfBlockerNG pfSense-specific blocker | OPNsense replacement unapproved | planner tests | Mentor decision for native DNSBL replacement |
| 18 | BLOCKED_INPUT_DATA | Traffic shaper limiter planner | LIVE_VERIFIED settings get | input blocker tests | Provide WAN speeds and controlled shaper write test |
| 19 | BLOCKED_INPUT_DATA | Firewall alias/rule/NAT non-destructive planner | LIVE_VERIFIED search endpoints | conflict tests | Resolve legacy interface names in workbook/input |
| 20 | DRY_RUN_READY | Captive portal zone planner | LIVE_VERIFIED search/get | planner tests | Controlled zone create/read-back |

## Combined Status 01-20

| Module | Final State |
| --- | --- |
| 01 | COMPLETE_PRODUCTION_VERIFIED detector scope |
| 02 | COMPLETE_PRODUCTION_VERIFIED controlled OPT1 scope; dry-run safe baseline |
| 03 | COMPLETE_PRODUCTION_VERIFIED current no-package scope |
| 04 | REQUIRES_USER_DECISION |
| 05 | COMPLETE_PRODUCTION_VERIFIED |
| 06 | BLOCKED_DYNAMIC_PERSISTENCE |
| 07 | PRODUCTION_WRITE_READY |
| 08 | PRODUCTION_WRITE_READY |
| 09 | BLOCKED_PRODUCTION_SAFETY |
| 10 | BLOCKED_DEPENDENCY |
| 11 | BLOCKED_DEPENDENCY |
| 12 | BLOCKED_DEPENDENCY |
| 13 | BLOCKED_DEPENDENCY |
| 14 | DRY_RUN_READY |
| 15 | BLOCKED_DEPENDENCY |
| 16 | BLOCKED_DEPENDENCY |
| 17 | NOT_APPLICABLE |
| 18 | BLOCKED_INPUT_DATA |
| 19 | BLOCKED_INPUT_DATA |
| 20 | DRY_RUN_READY |

## Validation Results

- `python -m compileall libs tests`: PASS
- `python -m unittest discover -s tests -q`: PASS, 145 tests
- `python .\composite_run.py`: PASS in dry-run/read-only mode through Module 20
- Production writes performed: 0

## Defects Found and Fixed

- `config.ini` was accidentally written with a UTF-8 BOM during editing; removed the BOM so `configparser` loads normally.
- A malformed safety line was repaired by replacing the `[safety]` block with all existing and new approval gates set to `false`.

## Final Recommendation

Proceed with the already listed production checkpoints only after mentor decisions are made. Modules 14-20 are now implemented to the strongest safe state possible without production writes, plugin installation, workbook mutation, or guessing unsupported OPNsense APIs.
