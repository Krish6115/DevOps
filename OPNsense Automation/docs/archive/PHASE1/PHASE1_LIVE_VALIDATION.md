# Phase 1B API Schema Discovery

Date: 2026-09-01
Target project: `C:\Users\Admin\Desktop\Opnsense`
Target firewall: OPNsense CE 26.7
Mode: authenticated API, GET-only, read-only, dry-run

## Result

PASS for authenticated read-only API discovery.

No firewall writes were performed. No package installation was performed. No POST, PUT, PATCH, or DELETE request was sent during the discovery run.

## Authentication

Credentials are stored outside source using environment variables:

- `OPNSENSE_API_KEY`
- `OPNSENSE_API_SECRET`

The variables were available from Windows User scope and were injected into the current process for this run. Secret values were not printed or written to docs/logs.

## Endpoint Results

| Endpoint | Status | Notes |
|---|---:|---|
| `/api/core/system/status` | PASS | Returned `metadata` |
| `/api/core/initial_setup/get` | PASS | Returned `wizard` model |
| `/api/interfaces/overview/interfaces_info` | PASS | Returned interface rows |
| `/api/interfaces/settings/get` | PASS | Returned global interface settings |
| `/api/routing/settings/get` | PASS | Returned routing gateway model |
| `/api/routing/settings/search_gateway` | PASS | Returned dynamic gateway rows |
| `/api/core/firmware/status` | PASS | Returned firmware/product status |
| `/api/core/firmware/info` | FAIL | GET returned incomplete body; not required for safe Phase 1B |
| `/api/core/firmware/packages` | FAIL | GET returned 404 endpoint not found |
| `/api/kea/dhcpv4/get` | PASS | Returned Kea DHCPv4 model |
| `/api/dhcpv4/service/status` | FAIL | GET returned 404 endpoint not found |
| `/api/dnsmasq/settings/get` | PASS | Returned Dnsmasq DNS/DHCP model |

Detailed result file: `docs/api_samples/phase1b_endpoint_results.json`.

## Captured API Samples

- `docs/api_samples/system.json`
- `docs/api_samples/initial_setup.json`
- `docs/api_samples/interfaces.json`
- `docs/api_samples/gateways.json`
- `docs/api_samples/routing.json`
- `docs/api_samples/dhcp.json`
- `docs/api_samples/firmware.json`

`packages.json` was not captured from `/api/core/firmware/packages` because the endpoint returned 404. Package capability mapping remains unverified.

## Actual Interface Mapping

| Identifier | Description | Device | Address | Status | Notes |
|---|---|---|---|---|---|
| `wan` | WAN | `vtnet0` | `192.168.49.41/16` | up | DHCP, default route present |
| `lan` | LAN | `vtnet1` | `192.168.1.1/24` | up | Static LAN |
| empty | Unassigned Interface | `vtnet2` | none | up | Detected but not assigned |
| `lo0` | Loopback | `lo0` | `127.0.0.1/8`, `::1/128` | up | internal |
| empty | Unassigned Interface | `enc0` | none | down | internal/tunnel device |
| empty | Unassigned Interface | `pflog0` | none | down | packet filter log device |

Important: current `config.ini` expects `wan,opt1`, but live OPNsense currently exposes only assigned `wan` and `lan`; `vtnet2` is physically present but unassigned. Any write phase that depends on `opt1` must first implement/verify interface assignment.

## Actual Gateway Mapping

| Name | Interface | Device | Gateway | IP Protocol | Status | Dynamic |
|---|---|---|---|---|---|---|
| `WAN_DHCP6` | `wan` | `vtnet0` | dynamic IPv6 | `inet6` | Online | true |
| `WAN_DHCP` | `wan` | `vtnet0` | `192.168.0.1` | `inet` | Online | true |

Current `config.ini` also references `FIBER_40MBPS_AIRTEL_DHCP`, but that gateway does not exist in the live gateway search result yet.

## DHCP Backend Discovery

Both read-only models are relevant:

- Kea DHCPv4 endpoint exists: `/api/kea/dhcpv4/get`.
- Dnsmasq DNS/DHCP endpoint exists: `/api/dnsmasq/settings/get`.
- `/api/dhcpv4/service/status` is not a valid endpoint on this target.

Observed Kea state: `dhcpv4.general.enabled = 0`.

Module 09/10 migration must not assume the old pfSense ISC DHCP page model. Backend detection should use these OPNsense-specific APIs.

## Firmware / Package Discovery

`/api/core/firmware/status` is valid and returned OPNsense product metadata:

- product: OPNsense
- product version: 26.7
- product latest: 26.7.3
- OS: FreeBSD 15.1-RELEASE-p1
- repository status: ok
- reboot required: no

Package list discovery remains incomplete because `/api/core/firmware/packages` returned 404 and `/api/core/firmware/info` returned an incomplete body through the current urllib client. Do not enable package capabilities until a safe package metadata endpoint is verified.

## Module 01 Validation

Module 01 passed live read-only validation.

Verified endpoints:

- `/api/core/system/status`
- `/api/core/initial_setup/get`

Conclusion: OPNsense management/API is reachable. Bootstrap writes remain intentionally blocked until a verified write plan is approved.

## Module 02 Validation

Module 02 passed live read-only/dry-run validation.

It discovered interfaces, routing, gateways, and global interface settings without modifying firewall state.

Current desired-vs-current gaps:

| Area | Desired | Current | Action Before Write Phase |
|---|---|---|---|
| OPT1 | `opt1` expected | `vtnet2` detected but unassigned | implement/verify safe interface assignment |
| OPT1 gateway | `FIBER_40MBPS_AIRTEL_DHCP` expected | not present | create only after OPT1 assignment and gateway model validation |
| DNS desired | `8.8.8.8,8.8.4.4,4.2.2.2` | WAN ifctl reports `8.8.4.4` and `1.1.1.1` | verify correct OPNsense settings endpoint before write |
| DHCP backend | `auto` | Kea and Dnsmasq models available, Kea disabled | decide backend in Module 09/10 migration |

Fields deliberately left untouched:

- WAN/LAN addressing
- default route
- gateway objects
- DNS
- DHCP
- firewall
- WebGUI access

## Module 03 Validation

Module 03 passed because no package capabilities are enabled in `config.ini`.

One bug was fixed during this checkpoint: firmware status is a read operation and now uses `GET` instead of `POST`, preserving read-only safety.

Package install writes remain blocked by:

- `dry_run=true`
- `api.read_only=true`
- no enabled/verified package capabilities

## Unsafe / Unverified Assumptions

- `opt1` cannot be treated as configured until `vtnet2` is assigned.
- `FIBER_40MBPS_AIRTEL_DHCP` does not currently exist and must not be assumed.
- Package names remain unverified.
- DHCP write payloads remain unverified.
- No write endpoint should be used until a module-specific write plan is approved.

## Exact Next Step

Proceed to a write-design checkpoint for Modules 01-03 only after approving the desired handling of `vtnet2`/`opt1` and identifying the correct package metadata endpoint.
