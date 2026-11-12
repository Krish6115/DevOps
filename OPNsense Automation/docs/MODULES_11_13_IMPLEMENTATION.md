# OPNsense Modules 11-13 Implementation

Date: 2026-09-08
Project: C:\Users\Admin\Desktop\Opnsense
pfSense reference: C:\Users\Admin\Desktop\pfSense_Installer\pfsense\Current_Script
Scope: Modules 11, 12, and 13 only
Safety mode: dry-run/read-only

## Executive Summary

Modules 11-13 have been implemented in the standalone OPNsense architecture using API-first planners, workbook-backed input parsing, centralized `RunContext`, centralized API client behavior, secret redaction, dry-run semantics, and explicit approval gates. No production writes were performed. Live read-only discovery shows the FreeRADIUS API endpoints return HTTP 404 on the current firewall, which means `os-freeradius` is not installed, not enabled, or not exposed to the API user. Therefore the modules are implementation-ready but live production validation is blocked by package/API availability.

Official OPNsense evidence: the FreeRADIUS plugin API documents `general`, `client`, `user`, and `service` endpoints under `/api/freeradius/...`, including `general/get`, `client/search_client`, `user/search_user`, and `service/status`.

## Execution Order

The updated order through Module 13 is:

1. 01 Initial Bootstrap
2. 02 Basic Settings
3. 03 Install Packages
4. 04 Groups/User Manager
5. 05 Gateway Groups
6. 06 Gateway Monitor IPs
7. 09 DHCP Server
8. 10 DHCP Static Mappings
9. 07 DNS Resolver
10. 08 DNS Overrides
11. 11 FreeRADIUS Base
12. 12 FreeRADIUS MACs
13. 13 FreeRADIUS Users

Modules 11-13 belong after package handling and core network/DNS planning. They are security/authentication services that later Captive Portal style modules will depend on. They do not resolve or bypass the open decisions in Modules 04, 06, 09, or 10.

## Shared Implementation

### New shared helper

`libs/freeradius_common.py`

Purpose:

- Parse `freeradius_users` workbook rows.
- Parse `freeradius_MACs` workbook rows.
- Normalize MAC addresses.
- Validate usernames, passwords, MACs, and numeric legacy fields.
- Build FreeRADIUS user payloads.
- Build approval gates.
- Detect missing FreeRADIUS plugin/API errors.
- Redact sensitive payloads through the existing helper.

This keeps duplicated parsing and validation out of Modules 12 and 13.

### Configuration additions

`config.ini` now includes:

```ini
[freeradius]
enabled = true
client_name = captive_portal
client_ip = 192.168.1.1
shared_secret = env:OPNSENSE_RADIUS_SECRET
auth_port = 1812
acct_port = 1813
enable_service = true
log_authbadpass = true
log_authgoodpass = true
vlanassign = false
password_encryption = Cleartext-Password
mac_password_source = mac
```

New safety gates were added and remain false:

```ini
freeradius_base_approved = false
freeradius_macs_approved = false
freeradius_users_approved = false
```

Secrets are not committed. The RADIUS shared secret is read from `OPNSENSE_RADIUS_SECRET`.

## Module 11 - FreeRADIUS Base

### Legacy pfSense intent

Legacy source:

`libs_older_version/a_11_freeRadius.py`

The legacy pfSense module configured:

- FreeRADIUS general settings.
- Authentication success/failure logging.
- Stripped names.
- Hostname lookups.
- Plain MAC authentication.
- Authentication listener on `* : 1812`.
- Accounting listener on `* : 1813`.
- RADIUS client named `captive_portal` using the LAN IP and Captive Portal password.

### OPNsense equivalent

OPNsense FreeRADIUS plugin API exposes:

- `/api/freeradius/general/get`
- `/api/freeradius/general/set`
- `/api/freeradius/client/search_client`
- `/api/freeradius/client/get_client`
- `/api/freeradius/client/add_client`
- `/api/freeradius/client/set_client/{uuid}`
- `/api/freeradius/service/reconfigure`
- `/api/freeradius/service/status`

The OPNsense General model exposes `enabled`, `vlanassign`, `log_authbadpass`, and `log_authgoodpass`. The pfSense listener-specific fields are not exposed through the verified OPNsense General model and are therefore not guessed.

### Current live state

Live read-only API calls returned HTTP 404 for `/api/freeradius/general/get`, so the module reports `BLOCKED_DEPENDENCY`.

### Desired state

- Enable FreeRADIUS service if configured.
- Configure auth success/failure logging.
- Configure RADIUS client `captive_portal` at LAN IP.
- Use shared secret from environment/configuration.

### Safety behavior

The module returns:

- `NO_OP` if current state already matches.
- `DRY_RUN_READY` if changes are needed and schema is available.
- `BLOCKED_SCHEMA_VERIFICATION` if required schema/config is missing.
- `BLOCKED_DEPENDENCY` if the FreeRADIUS API is not available.

Production write remains blocked unless `dry_run=false`, `api.read_only=false`, and `freeradius_base_approved=true` in a separate controlled write checkpoint.

## Module 12 - FreeRADIUS MAC Entries

### Legacy pfSense intent

Legacy source:

`libs_older_version/a_12_freeRadiusMAC.py`

The legacy pfSense module read `freeradius_MACs` and created authorized MAC entries with optional session, login-time, total-time, traffic, and bandwidth fields. The migrated pfSense version added idempotency by detecting existing MACs before adding new rows.

### OPNsense equivalent

The official OPNsense FreeRADIUS API documentation does not expose a separate `authorizedmacs` controller. The closest OPNsense-native model exposed by the API is the FreeRADIUS `user` model. That model allows usernames containing MAC-style characters and represents computer or human identities. Therefore Module 12 builds a dry-run plan to represent MAC-auth identities as FreeRADIUS user records, keyed by normalized MAC address.

This is deliberately isolated in the planner. If a later live schema/plugin version exposes a dedicated MAC endpoint, only Module 12/common mapping should change.

### Input data

Workbook sheet: `freeradius_MACs`

Live read-only count: 17 desired MAC entries.

All optional limit fields are currently empty in the workbook, so no unsupported legacy limit data is lost in the current input.

### Safety behavior

Identity: normalized MAC address.

The planner validates:

- MAC format.
- Duplicate desired MACs.
- Username/password schema compatibility.
- Existing object collisions.

It refuses blind overwrite if a MAC identity exists with different visible fields.

Current live status: `BLOCKED_DEPENDENCY` because `/api/freeradius/user/search_user` returned HTTP 404.

## Module 13 - FreeRADIUS Users

### Legacy pfSense intent

Legacy source:

`libs_older_version/a_13_freeRadiusUsers.py`

The legacy module read `freeradius_users` and created FreeRADIUS users with password, description, and optional session/bandwidth restrictions. The migrated pfSense version added idempotency by detecting existing users before adding new ones.

### OPNsense equivalent

OPNsense FreeRADIUS API user endpoints:

- `/api/freeradius/user/search_user`
- `/api/freeradius/user/get_user`
- `/api/freeradius/user/add_user`
- `/api/freeradius/user/set_user/{uuid}`
- `/api/freeradius/service/reconfigure`

The OPNsense user model exposes username, password, password encryption, description, and optional policy/limit fields.

### Input data

Workbook sheet: `freeradius_users`

Live read-only count: 33 desired users.

All optional limit fields are currently empty in the workbook, so the current migration scope is username/password/description only.

### Safety behavior

Identity: username.

The planner validates:

- Username format.
- Password format.
- Duplicate desired usernames.
- Existing object collisions.

It returns `NO_OP` for already present users with matching visible fields, `DRY_RUN_READY` for missing users, and conflict statuses for unsafe mismatches.

Current live status: `BLOCKED_DEPENDENCY` because `/api/freeradius/user/search_user` returned HTTP 404.

## Live Read-Only Discovery

Evidence file:

`docs/api_samples/modules11_13_live_readonly.json`

Results:

| Module | Live status | Evidence |
| --- | --- | --- |
| 11 | BLOCKED_DEPENDENCY | `/api/freeradius/general/get` returned HTTP 404. |
| 12 | BLOCKED_DEPENDENCY | `/api/freeradius/user/search_user` returned HTTP 404; 17 MAC rows parsed. |
| 13 | BLOCKED_DEPENDENCY | `/api/freeradius/user/search_user` returned HTTP 404; 33 user rows parsed. |

## Test Results

Commands executed:

| Command | Result |
| --- | --- |
| `py -m compileall .` | PASS |
| `py -m unittest discover -s tests -v` | PASS, 135 tests |
| `py .\composite_run.py` | PASS, safe dry-run/read-only |

New tests added:

- Module 11 NO_OP when base config matches.
- Module 11 CREATE plan for missing client.
- Module 11 UPDATE plan for general settings drift.
- Module 11 schema blocker for missing general schema.
- Module 12 NO_OP by MAC identity.
- Module 12 CREATE plan for missing MAC identity.
- Module 12 invalid MAC blocker.
- Module 13 NO_OP by username identity.
- Module 13 CREATE plan for missing user.
- Module 13 duplicate username blocker.
- Read-only POST blocking for FreeRADIUS endpoints.

## Production Write Status

No production writes were performed.

Modules 11-13 are not production verified because the live OPNsense FreeRADIUS API is unavailable. The exact next step is to install/verify `os-freeradius` through a separately approved Module 03 package checkpoint, then rerun Modules 11-13 in read-only mode to capture real schemas before any write approval.

## Known Blockers

| Module | Blocker |
| --- | --- |
| 11 | FreeRADIUS plugin/API unavailable on live firewall. |
| 12 | Same dependency; MAC representation through user model needs live plugin schema confirmation before production write. |
| 13 | Same dependency; user schema endpoints unavailable live. |

## Safety Confirmation

- `dry_run = true`
- `api.read_only = true`
- all approval gates remain false
- production writes performed: 0
- pfSense files modified: 0
- workbook/input files modified: 0
- Modules 14+ modified: 0


## Finalization Update - 2026-09-10

Modules 11-13 now include guarded controlled-write helper paths in addition to dry-run planners:

- Module 11: snapshot, general settings update, client create/update, service reconfigure, read-back semantic verification, rollback for created client/general restore on failure.
- Module 12: MAC identity create helper, service reconfigure, read-back semantic verification, rollback for records created in the same run.
- Module 13: user create helper, service reconfigure, read-back semantic verification, rollback for records created in the same run.

These helpers are unit-tested with mock API transports. They were not executed against production because the live FreeRADIUS API remains unavailable and `dry_run=true` / `api.read_only=true` remain active.
