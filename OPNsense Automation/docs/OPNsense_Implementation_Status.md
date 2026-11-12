# OPNsense Implementation Status - Helpers + Modules 01-03

Status: Phase 1D controlled Module 02 live validation complete.

## Implemented Files

- `config.ini`
- `composite_run.py`
- `libs/a_00_includes_config.py`
- `libs/a_00_includes_datafetcher.py`
- `libs/a_00_includes_driver.py`
- `libs/a_00_includes_functions.py`
- `libs/a_01_initialBootstrap.py`
- `libs/a_02_basicSettings.py`
- `libs/a_03_installPackages.py`
- `tests/test_config.py`
- `tests/test_api_client.py`
- `tests/test_modules_01_03.py`
- `tests/test_module02_planning.py`

## Architecture

The OPNsense implementation is separate from the pfSense project. The pfSense source remains read-only reference material.

The foundation uses this flow:

`config.ini -> load_config/validate_config -> RunContext -> OPNsenseApiClient or lazy Selenium adapter -> module -> ModuleResult`

## Helper Status

- `a_00_includes_config.py`: loads normalized OPNsense config and validates IPs, ports, CIDRs, list lengths, DHCP ranges, gateway counts, API credentials when enabled, package mappings, and the secondary WAN assignment plan.
- `a_00_includes_datafetcher.py`: keeps workbook and Google Sheets input reusable. It returns raw normalized row arrays and does not create OPNsense payloads.
- `a_00_includes_driver.py`: implements lazy Selenium driver creation. Importing this helper does not start Firefox. The OPNsense project now uses the configured Firefox binary and a verified GeckoDriver path.
- `a_00_includes_functions.py`: provides rotating logging, secret redaction, RunContext, ModuleResult, generic API client, and shared API utilities.

## Module 01

`a_01_initialBootstrap.py` verifies OPNsense management/API reachability when API credentials are enabled. It uses documented endpoints:

- `/api/core/system/status`
- `/api/core/initial_setup/get`

It does not blindly run a first-boot wizard and does not change firewall state in this phase.

Live status: PASS through authenticated read-only API.

## Module 02

`a_02_basicSettings.py` validates desired baseline configuration and performs safe discovery through documented APIs:

- `/api/interfaces/overview/interfaces_info`
- `/api/routing/settings/get`
- `/api/routing/settings/search_gateway`
- `/api/interfaces/settings/get`

Controlled live write validation completed for the secondary WAN dependency chain:

- `opt1` assigned to `vtnet2` through `/api/interfaces/assignment/add_item` and `/api/interfaces/assignment/reconfigure`.
- API did not expose a verified per-interface configuration write path for `opt1`, so Module 02 uses a narrow Selenium GUI fallback for `/interfaces.php?if=opt1`.
- The fallback enables OPT1, sets IPv4 to DHCP, disables IPv6 when configured, marks it as an upstream gateway interface, saves, applies, and verifies through API read-back.
- Second live execution was idempotent and returned `changed=False`.

Current live read-back:

- WAN: `vtnet0`, enabled, DHCP, up.
- LAN: `vtnet1`, enabled, static `192.168.1.1/24`, up.
- OPT1: `vtnet2`, enabled, DHCP, up.
- Dynamic OPNsense gateway discovered for OPT1: `OPT1_DHCP`.

The live write gate is closed after validation:

- `[automation] dry_run = true`
- `[api] read_only = true`
- `[safety] interface_assignment_approved = false`

## Module 03

`a_03_installPackages.py` implements capability-driven package/plugin handling. It does not reuse pfSense package names automatically. It uses documented firmware endpoints:

- `/api/core/firmware/status`
- `/api/core/firmware/details/{package_name}`
- `/api/core/firmware/install/{package_name}`

Package mappings must be explicitly configured and marked `verified=true` before installation is attempted.

Live status: PASS because no package capabilities are currently enabled in `config.ini`.

## Validation

- Syntax validation: `py -m compileall .` PASS.
- Unit tests: `py -m unittest discover -s tests -v` PASS, 20/20.
- Safe composite run: `py .\composite_run.py` PASS in dry-run/read-only mode.
- WebGUI reachability: Selenium reached and logged into `https://192.168.1.1/interfaces.php?if=opt1`; `curl.exe -k -I https://192.168.1.1/` returned an HTTP response from OPNsense.

## Intentionally Not Implemented

- Modules 04-25.
- System/admin settings writes.
- WebGUI port/protocol mutation.
- DHCP backend writes.
- Package mappings not verified on live OPNsense.
- Full OPNsense first-boot wizard automation.

## Known Limitations

- OPNsense dynamic runtime gateway names differ from pfSense legacy names. Later modules must map business gateway identity to live OPNsense runtime identity, for example `FIBER_40MBPS_AIRTEL_DHCP` maps to discovered `OPT1_DHCP` in the current environment.
- API per-interface configuration endpoints for OPT1 were not verified; GUI fallback is used only for that gap.
- Package/plugin names must still be confirmed on the target OPNsense CE repository before enabling package installation.

## Next Step

Proceed to the next approved checkpoint: package capability read-only discovery for Module 03, or begin Module 04 design only after explicit approval to move beyond the Modules 01-03 foundation.
