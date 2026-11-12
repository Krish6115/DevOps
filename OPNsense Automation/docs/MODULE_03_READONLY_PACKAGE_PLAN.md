# Module 03 Read-Only Package Plan

Date: 2026-09-01
Module: `libs/a_03_installPackages.py`
Mode: dry-run/read-only

## Current Behavior

Module 03 reads enabled package capabilities from `config.ini`. No package capabilities are currently enabled, so no package install action is attempted.

## Compatibility Fix Applied

Firmware status is a read operation. The module now uses:

- `GET /api/core/firmware/status`

instead of a POST call for the status payload.

## Package Endpoints

| Endpoint | Status |
|---|---:|
| `/api/core/firmware/status` | PASS |
| `/api/core/firmware/info` | FAIL - incomplete body through current client |
| `/api/core/firmware/packages` | FAIL - 404 endpoint not found |

## Package Install Plan

Package installation remains blocked until package metadata and capability mappings are verified. In a future write phase, installation must require:

- verified package mapping in `config.ini`
- `dry_run=false`
- `api.read_only=false`
- explicit approved package install endpoint

## Current Result

Live Module 03 execution result: PASS, no packages enabled, no changes made.
