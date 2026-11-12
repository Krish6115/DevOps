# Phase 3 Implementation Report

Date: 2026-09-17
Scope executed in this checkpoint: Module 03 package ownership and downstream Module 15 API verification. No changes were made to Modules 26-28 or the pfSense reference project.

## Code Changes

### config.ini
- Added `package_install_approved = false` under `[safety]`.
- Kept global defaults restored: `dry_run = true`, `api.read_only = true`, all approvals false.
- Updated package capability map:
  - `freeradius -> os-freeradius`
  - `ddclient -> os-ddclient`
  - `wol -> os-wol`
  - Monit is marked disabled as a package capability because live firmware catalog did not contain `os-monit`, while `/api/monit/*` APIs are available.

### libs/a_00_includes_config.py
- Config loading remains BOM-safe through `encoding="utf-8-sig"`.
- Added `package_install_approved` to `ModuleApprovalConfig`.
- Fixed package capability loading so `[packages] capabilities = ...` is authoritative. Previously every enabled `[package_capability.*]` section was loaded even when omitted from `capabilities`.

### libs/a_03_installPackages.py
- Added live package-state detection using `GET /api/core/firmware/info/{package_name}`.
- Keeps `GET /api/core/firmware/status` for firmware baseline.
- Uses `POST /api/core/firmware/details/{package_name}` and `POST /api/core/firmware/install/{package_name}` only when all write gates are open.
- Enforces three write gates: `dry_run=false`, `api.read_only=false`, and `package_install_approved=true`.
- Performs read-back after install request with `GET /api/core/firmware/info/{package_name}`.

## API Endpoints Verified

| Endpoint | Method | Result | Use |
|---|---|---|---|
| `/api/core/firmware/status` | GET | 200 | Firmware baseline |
| `/api/core/firmware/info/os-freeradius` | GET | 200 | Package catalog/install state |
| `/api/core/firmware/info/os-ddclient` | GET | 200 | Package catalog/install state |
| `/api/core/firmware/info/os-wol` | GET | 200 | Package catalog/install state |
| `/api/core/firmware/details/os-ddclient` | POST | 200 during controlled run | Package detail/install preparation |
| `/api/core/firmware/install/os-ddclient` | POST | 200 during controlled run | Package install request |
| `/api/core/firmware/details/os-wol` | POST | 200 during controlled run | Package detail/install preparation |
| `/api/core/firmware/install/os-wol` | POST | 200 during controlled run | Package install request |
| `/api/dyndns/settings/get` | GET | 200 after DDClient install | Module 15 Dynamic DNS API |

## Controlled Writes Performed

A controlled Module 03 package test was attempted. Intended target was `os-wol` only, but a loader/config-selection bug caused both `os-ddclient` and `os-wol` to be processed.

Actual outcome:
- `os-ddclient`: install requested and live read-back now shows `installed=1`, `configured=1`.
- `os-wol`: install requested but live read-back still shows `installed=0`, `configured=0`.
- Safety config was restored immediately afterward.

Root cause:
- The config loader ignored `[packages] capabilities` and enabled all package capability sections with `enabled=true`.

Fix applied:
- `[packages] capabilities` is now authoritative. A controlled single-package test will only process the named capability.

## Read-Back Results

Final package state after checkpoint:

| Package | Installed | Configured | Notes |
|---|---:|---:|---|
| `os-freeradius` | 1 | 1 | Already installed before this checkpoint |
| `os-ddclient` | 1 | 1 | Installed during controlled Module 03 package test |
| `os-wol` | 0 | 0 | Install request returned 200 but did not persist as installed |
| `os-monit` | N/A | N/A | Not found in firmware catalog; Monit API is available |

## Idempotency Results

- Module 03 safe rerun reports `os-freeradius` and `os-ddclient` as `noop/installed`.
- Module 03 reports `os-wol` as `would_install` in safe mode because package remains missing.
- Composite safe run completed without writes.

## Downstream Effects

- Module 15 now reaches `/api/dyndns/settings/get` and returns `DRY_RUN` instead of `BLOCKED_DEPENDENCY`.
- Module 16 remains `BLOCKED_DEPENDENCY` because WOL API endpoints still return unavailable and `os-wol` did not install persistently.

## Remaining Phase 3 Work

| Module | Status | Remaining Work |
|---|---|---|
| 03 | COMPLETE_PENDING_CONTROLLED_WRITE | Controlled single-package retest for `os-wol`; identify why install request did not persist |
| 04 | BLOCKED_BUSINESS_DECISION | Privilege mapping exact/broader/no-equivalent decisions |
| 06 | COMPLETE_PENDING_CONTROLLED_WRITE | Dynamic DHCP gateway monitor persistence test |
| 09 | IMPLEMENTATION_DEFECT | Complete Kea writer and backend lifecycle |
| 10 | BLOCKED_INPUT | Determine 10.0.0.x mapping intent before writes |
| 11 | COMPLETE_PENDING_CONTROLLED_WRITE | Requires canonical `OPNSENSE_RADIUS_SECRET` and controlled write |
| 12 | COMPLETE_PENDING_CONTROLLED_WRITE | After Module 11 controlled write |
| 13 | BLOCKED_INPUT | Resolve workbook/user conflicts if present, then controlled write |
| 15 | COMPLETE_PENDING_CONTROLLED_WRITE | DDClient API now verified; writer still needed |
| 16 | PLATFORM_LIMITATION | `os-wol` did not install; WOL API still unavailable |
| 18 | BLOCKED_INPUT | WAN bandwidth inputs missing |
| 19 | BLOCKED_BUSINESS_DECISION | Legacy interface/gateway mappings unresolved |
| 20 | COMPLETE_PENDING_CONTROLLED_WRITE | Captive Portal zone writer controlled test needed |
| 21 | PLATFORM_LIMITATION | Allowed MAC API candidates return 404 |
| 22 | PLATFORM_LIMITATION | Allowed IP API candidates return 404 |
| 23 | BLOCKED_DEPENDENCY | Depends on 11 + 20 + canonical secret |
| 25 | PLATFORM_LIMITATION | File deployment mechanism not approved/verified |

## Fresh-Install Answer

Can a fresh OPNsense installation be provisioned by the automation without manually configuring each module?

NO, not yet.

This checkpoint completes the Module 03 package ownership foundation enough for FreeRADIUS and DDClient, but more controlled write paths and business decisions remain before the full 01-25 pipeline can honestly be called fresh-install complete.
