# Package API Discovery

Date: 2026-09-01
Target: OPNsense CE 26.7
Mode: package metadata discovery only; no package installation performed

## Endpoints Tested

| Endpoint | Status | Notes |
|---|---:|---|
| `/api/core/firmware/status` | PASS | Firmware/product status returned through the shared API client. |
| `/api/core/firmware/info` | PARTIAL VIA SHARED CLIENT | OPNsense/connection returned malformed or truncated chunked response to urllib. Do not consume truncated JSON from the shared client. |
| `/api/core/firmware/info` via `curl.exe --http1.0` | PASS | Full JSON saved as `docs/api_samples/firmware_info_live_http10.json`. |
| `/api/core/firmware/packages` | FAIL | 404 endpoint not found. |
| `/api/core/firmware/plugins` | FAIL | 404 endpoint not found. |
| `/api/core/firmware/search` | FAIL | 404 endpoint not found. |
| `/api/core/firmware/details/os-freeradius` | PASS | Read-style POST returned package/plugin details. No installation requested. |
| `/api/core/firmware/details/os-ddclient` | PASS | Read-style POST returned package/plugin details. No installation requested. |
| `/api/core/firmware/details/os-monit` | PASS EMPTY | Endpoint returned an empty list; `os-monit` was not present in the captured plugin list. |

## Firmware State

- Product: OPNsense
- Product version: 26.7
- Latest reported version: 26.7.3
- OS: FreeBSD 15.1-RELEASE-p1
- Repository: ok
- Reboot required: no

## Relevant Package/Plugin Candidates Observed

| Capability | Candidate | Type | Version | Installed | Configured | Notes |
|---|---|---|---|---:|---:|---|
| FreeRADIUS | `os-freeradius` | plugin | 1.10.2 | 0 | 0 | Verified available. |
| Dynamic DNS | `os-ddclient` | plugin | 1.31_1 | 0 | 0 | Verified available. |
| TFTP/PXE | `os-tftp` | plugin | 1.0 | 0 | 0 | Verified available in firmware info. |
| Wake on LAN | `os-wol` | plugin | 2.5_4 | 0 | 0 | Verified available in firmware info. |
| Service monitoring/watchdog equivalent | `monit` | base package | 6.0.0 | 0 | 0 | Base package exists; no `os-monit` plugin was observed. Migration design must verify service/API model separately. |
| Traffic monitoring | `os-vnstat` | plugin | 1.4 | 0 | 0 | Candidate for bandwidth history if needed later. |

## Module 03 Implication

Module 03 remains safe with no enabled package capabilities. Package installation must not be enabled until a controlled write checkpoint approves the package names and confirms the install API behavior.

The current package metadata source of truth is `docs/api_samples/firmware_info_live_http10.json`. The shared API client intentionally does not parse truncated `/firmware/info` bodies.
