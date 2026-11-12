# Antigravity Quickstart - OPNsense Migration

Project root: `C:\Users\Admin\Desktop\Opnsense`
Reference project, read-only: `C:\Users\Admin\Desktop\pfSense_Installer\pfsense\Current_Script`

## Start Here

```powershell
cd C:\Users\Admin\Desktop\Opnsense
python -m unittest discover -s tests -q
```

Expected current result:

```text
Ran 155 tests ... OK
```

## Secret Check

Do not print or paste secret values. Only confirm they exist.

```powershell
[bool]$env:OPNSENSE_API_KEY
[bool]$env:OPNSENSE_API_SECRET
[bool]$env:OPNSENSE_RADIUS_SECRET
```

## Safety Baseline

Before any work, verify:

```ini
[automation]
dry_run = true

[api]
enabled = true
read_only = true
```

All approval gates should be false unless the user explicitly authorizes one controlled production write.

## Current Status At A Glance

| Status | Modules |
|---|---|
| Production verified or complete no-op | 01, 02, 05, 24 |
| Dry-run ready / write pending | 03, 07, 08, 11, 12, 13, 14, 15, 20 |
| Blocked | 04, 06, 09, 10, 16, 18, 19, 21, 22, 23, 25 |
| Not applicable / replacement decision | 17 |

## Most Important Next Step

Continue with Module 04 schema resolution.

Latest facts:

- Live reads work.
- Privilege classification works.
- 23 unsafe privilege mappings remain.
- `/api/auth/group/add` direct payload returned 500.
- Removing `gid` still returned 500.
- Empty add returned 200 but no UUID.
- No production objects were created.

Do not enable Module 04 production writes until add, set, and delete schema is proven with a disposable object and safe cleanup.

## Controlled Write Checklist

1. Confirm dry-run evidence.
2. Confirm only the intended approval gate is true.
3. Temporarily set `api.read_only=false` only for the write window.
4. Read current state.
5. Resolve identities dynamically.
6. Capture pre-write snapshot.
7. Print concise final pre-write confirmation.
8. Write minimal change.
9. Reconfigure once if required.
10. Read back.
11. Verify semantic result.
12. Roll back only objects created by this run if safe.
13. Restore safety gates.
14. Update docs and tests.

## Files To Read First

- `docs/ANTIGRAVITY_HANDOFF.md`
- `docs/FRESH_INSTALL_AUTOMATION_FINAL_AUDIT.md`
- `docs/MODULE_04_PHASE3_IMPLEMENTATION.md`
- `docs/MODULES_04_10_COMPLETION_CHECKPOINT.md`
- `docs/MODULES_11_13_IMPLEMENTATION.md`
- `docs/MODULES_14_20_FINALIZATION.md`
- `config.ini`
- `composite_run.py`
- `libs/a_00_includes_functions.py`
- `libs/a_00_includes_config.py`

## Do Not Do These

- Do not edit the pfSense reference project.
- Do not expose secrets.
- Do not hardcode UUIDs.
- Do not claim success from POST success alone.
- Do not silently switch DHCP backend.
- Do not invent missing business decisions.
