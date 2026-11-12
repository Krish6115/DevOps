# Module 04 Implementation Status

Status: dry-run/read-only planner implemented.

## Verified

- Workbook rows load through existing `DataFetcher`.
- `/api/auth/group/search` returns existing groups.
- `/api/auth/user/search` returns existing users.
- `/api/auth/group/get` exposes available OPNsense privilege IDs and labels.
- `/api/auth/user/get` exposes user model structure.

## Current dry-run result

Module 04 returns `DRY_RUN` and reports planned group/user actions. No writes are attempted.

## Write gate

Writes require all of the following and still remain blocked because write paths are unverified:

- `dry_run=false`
- `api.read_only=false`
- `user_manager_approved=true`
- verified auth create/update endpoints

## Known limitations

Privilege text from pfSense must be mapped to OPNsense privilege IDs before write approval.
