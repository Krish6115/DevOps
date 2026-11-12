# Package Capability Mapping

Date: 2026-09-01
Target: OPNsense CE 26.7

| Capability | pfSense Package/Feature | OPNsense Candidate | Verified? | Notes |
|---|---|---|---:|---|
| FreeRADIUS | `freeradius3` | `os-freeradius` | Yes, availability only | Plugin metadata returned by `/api/core/firmware/details/os-freeradius`; install not tested. |
| Dynamic DNS | built-in/pfSense package flow | `os-ddclient` | Yes, availability only | Plugin metadata returned by `/api/core/firmware/details/os-ddclient`; install not tested. |
| TFTP/PXE | TFTP/PXE service | `os-tftp` | Yes, availability only | Present in captured `/api/core/firmware/info`; install/config API not tested. |
| Wake on LAN | `wol` package | `os-wol` | Yes, availability only | Present in captured `/api/core/firmware/info`; install/config API not tested. |
| Cron / scheduling | `cron` package | Native cron/system settings | Partial | Requires module-specific API confirmation. |
| Service watchdog | `service_watchdog` | `monit` package or native Monit model | Partial | Base `monit` package exists; no `os-monit` plugin observed. Functional replacement design still required. |
| pfBlockerNG | `pfblockerng` | Native aliases/DNS blocklists/plugin design | No | Requires redesign; no direct OPNsense pfBlockerNG equivalent assumed. |

No package capability is enabled in `config.ini`; Module 03 currently performs no install operations.

## Safety Rule

Availability verification is not installation approval. To install a package, a future checkpoint must explicitly set a `[package_capability.*]` section with `enabled=true`, `verified=true`, and must open the live write gate intentionally.
