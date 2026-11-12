# Module 01 API Discovery

Date: 2026-09-01
Module: `libs/a_01_initialBootstrap.py`
Mode: authenticated GET-only validation

## Purpose

Module 01 verifies that OPNsense is reachable through the management API and reads initial setup state. It does not perform bootstrap writes in Phase 1B.

## Endpoints Verified

| Endpoint | Status | Returned Top-Level Keys |
|---|---:|---|
| `/api/core/system/status` | PASS | `metadata` |
| `/api/core/initial_setup/get` | PASS | `wizard` |

## Current State Observed

Initial setup model exists and includes wizard values such as hostname, domain, DNS override state, language, WAN/LAN interface setup, and deployment type.

## Idempotency Assessment

Current behavior is safe and idempotent for Phase 1B because it performs only reads. It reports API reachability and preserves firewall state.

## Manual/Selenium Preconditions

No Selenium bootstrap is required for this checkpoint because API credentials now authenticate successfully. Any future write bootstrap must be separately approved and validated.
