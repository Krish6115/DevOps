# Phase 1D - Module 02 Controlled Write Validation

## Scope

Controlled validation of the OPNsense Module 02 secondary WAN dependency chain. This phase only targeted assignment and basic DHCP enablement for the secondary WAN interface.

## Starting State

- WAN mapped to `vtnet0` and was already up through DHCP.
- LAN mapped to `vtnet1` with `192.168.1.1/24`.
- `vtnet2` was present and up but not fully configured as a WAN.
- `opt1` had already been assigned to `vtnet2` by the controlled API assignment step, but it was disabled and had no IPv4 mode.

## Changes Applied

- Module 02 preserved the API-first assignment workflow using:
  - `/api/interfaces/assignment/add_item`
  - `/api/interfaces/assignment/reconfigure`
- Module 02 now uses a narrow Selenium GUI fallback for the verified API gap where per-interface configuration was not exposed by the tested API endpoints.
- The fallback opens `/interfaces.php?if=opt1`, logs in only if required, and configures:
  - Enable interface: checked
  - Description: `OPT1`
  - IPv4 Configuration Type: `DHCP`
  - IPv6 Configuration Type: `none` because `ipv6_enabled=false`
  - Upstream gateway / gateway interface: checked
  - Save and Apply Changes

## Live Validation Results

Module command:

```powershell
py -m libs.a_02_basicSettings
```

Result:

- First live run: `PASS`, `changed=True`.
- Second live run: `PASS`, `changed=False`.
- Idempotency confirmed: the second run did not reassign the interface or resave the GUI form.

## Read-Back State

API read-back confirmed:

| Interface | Device | Enabled | Link Type | Address | Status |
| --- | --- | --- | --- | --- | --- |
| WAN | vtnet0 | true | dhcp | 192.168.49.41/16 | up |
| LAN | vtnet1 | true | static | 192.168.1.1/24 | up |
| OPT1 | vtnet2 | true | dhcp | 192.168.49.43/16 | up |

Gateway read-back confirmed dynamic OPNsense gateway discovery:

| Gateway | Interface | Gateway IP | Status | Dynamic |
| --- | --- | --- | --- | --- |
| WAN_DHCP | wan | 192.168.0.1 | Online | true |
| WAN_DHCP6 | wan | none | Online | true |
| OPT1_DHCP | opt1 | 192.168.0.1 | Online | true |
| OPT1_GW | opt1 | none | Online | true |

## WebGUI Reachability

- Selenium successfully reached `https://192.168.1.1/interfaces.php?if=opt1` and completed login.
- `curl.exe -k -I https://192.168.1.1/` confirmed the WebGUI listener responded. The unauthenticated response was `403 Forbidden`, which confirms reachability but no authenticated session in curl.

## Bugs Found and Fixed

1. OPNsense project could not start Selenium because `geckodriver.exe` was configured as a relative path and was not on PATH.
   - Fixed by setting the OPNsense config to the known working GeckoDriver path.
   - Updated driver helper to honor the configured Firefox binary path.

2. Bootstrap-styled `<select>` controls intercepted Selenium native `Select(...).select_by_value()` clicks.
   - Fixed by setting the native select value through JavaScript and dispatching a `change` event.

3. Bootstrap/footer overlay intercepted checkbox clicks near the page bottom.
   - Fixed by setting checkbox state through JavaScript and dispatching a `change` event.

4. Module 02 plan output had duplicate `interface_reconfigure` keys.
   - Fixed the reporting dictionary.

## Safety State After Validation

The live write gate was closed after validation:

- `[automation] dry_run = true`
- `[api] read_only = true`
- `[safety] interface_assignment_approved = false`

API and Selenium remain enabled for read-only discovery and future controlled checkpoints.

## Remaining Notes

- OPNsense creates dynamic runtime gateway names such as `OPT1_DHCP`, not the legacy pfSense gateway name `FIBER_40MBPS_AIRTEL_DHCP`.
- Later gateway-group logic must map business gateway identity to live OPNsense runtime gateway identity instead of assuming legacy names.
