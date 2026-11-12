# Module 04 Phase 3 Implementation - Users / Groups / Privileges

## Final Status

**BLOCKED_SCHEMA**

Module 04 can read live OPNsense user/group/privilege state and build a fresh-install desired-state plan from the workbook. It does **not** perform production writes yet because the live OPNsense auth write lifecycle is not fully verified and privilege mapping remains unsafe for a subset of legacy pfSense privilege names.

## Legacy pfSense Behavior

Legacy Module 04 reads two workbook sheets:

- `usergroups_previliges`
- `users`

Legacy behavior:

1. For each workbook group, create the group if it does not exist.
2. Open the group privilege page.
3. Select all privileges.
4. Deselect the privileges listed in the workbook as denied privileges.
5. Save the group.
6. Create workbook users if absent.
7. Add users to configured groups.
8. Existing users/groups are not destructively deleted.

The legacy privilege model is security-sensitive because it effectively creates broad access and subtracts denied items.

## Live OPNsense API Evidence

Read endpoints verified live:

| Endpoint | Method | Status | Notes |
| --- | --- | --- | --- |
| `/api/auth/group/search` | GET | LIVE_VERIFIED | Returns rows such as `admins` with uuid/gid/member data. |
| `/api/auth/group/get` | GET | LIVE_VERIFIED | Returns group template including `priv`, `member`, `source_networks`. |
| `/api/auth/user/search` | GET | LIVE_VERIFIED | Returns rows such as `root` with uuid/uid/group membership data. |
| `/api/auth/user/get` | GET | LIVE_VERIFIED | Returns user template including shell, language, privileges, memberships. |
| `/api/auth/priv/search` | GET | LIVE_VERIFIED | Returns OPNsense privilege catalog. |

Write endpoints status:

| Endpoint | Method | Status | Evidence |
| --- | --- | --- | --- |
| `/api/auth/group/add` | POST | BLOCKED_SCHEMA | Direct payload returned HTTP 500. Empty add returned HTTP 200 but no UUID was exposed for safe `set/{uuid}` follow-up. |
| `/api/auth/group/set/{uuid}` | POST | NOT_VERIFIED_FOR_MODULE04 | Cannot be safely called until create UUID lifecycle is confirmed. |
| `/api/auth/group/del/{uuid}` | POST | NOT_VERIFIED_FOR_MODULE04 | Rollback path exists in code but production delete is not exercised for Module 04. |
| `/api/auth/user/add` | POST | NOT_VERIFIED_FOR_MODULE04 | Not attempted after group create schema remained unresolved. |
| `/api/auth/user/set/{uuid}` | POST | NOT_VERIFIED_FOR_MODULE04 | Not attempted. |
| `/api/auth/user/del/{uuid}` | POST | NOT_VERIFIED_FOR_MODULE04 | Not attempted. |

## Desired Fresh-Install Objects

From workbook:

| Type | Name | Planned action on current live VM |
| --- | --- | --- |
| Group | `old_network_adm_grp` | CREATE |
| Group | `network_adm_grp` | CREATE |
| User | `network_admin` | CREATE |

Current live state during final dry-run:

- Groups: `admins`
- Users: `root`

## Privilege Mapping Summary

Module 04 now classifies legacy privilege text as:

- `EXACT_EQUIVALENT`: prefix-stripped legacy `WebCfg - ...` exactly matches a live OPNsense privilege name.
- `BROADER_EQUIVALENT`: a renamed/merged OPNsense privilege exists but may grant broader or different access.
- `NO_EQUIVALENT`: no live OPNsense privilege was found.
- `NOT_VERIFIED`: ambiguous matches.

Final live dry-run found **23 unsafe privilege mappings**. These remain blocked.

Examples:

| Legacy privilege | Classification | OPNsense mapping |
| --- | --- | --- |
| `WebCfg - All pages` | EXACT_EQUIVALENT | `All pages` |
| `WebCfg - Services: FreeRADIUS` | EXACT_EQUIVALENT | `Services: FreeRADIUS` |
| `WebCfg - System: User Manager` | BROADER_EQUIVALENT | `System: Access: Management` |
| `WebCfg - System: User Password Manager` | BROADER_EQUIVALENT | `Lobby: Password` |
| `User - Config: Deny Config Write` | NO_EQUIVALENT | none |
| `User - System: Copy files (scp)` | NO_EQUIVALENT | none |

## Implementation Changes

Module 04 now:

- Builds desired groups/users from workbook data.
- Reads live OPNsense groups/users/templates/privileges through API.
- Produces a structured plan with safe object actions separated from privilege assignment.
- Redacts passwords and sensitive fields in output.
- Classifies privileges conservatively.
- Blocks production writes unless auth write schema is explicitly live-verified.
- Preserves default safety gates: `dry_run=true`, `api.read_only=true`, `user_manager_approved=false`.

## Controlled Write Evidence

A controlled write was attempted only after enabling:

- `dry_run=false`
- `api.read_only=false`
- `user_manager_approved=true`

Results:

1. Direct `POST /api/auth/group/add` with create payload returned HTTP 500.
2. Payload was corrected to remove server-assigned identity fields like `gid`.
3. Corrected direct payload still returned HTTP 500.
4. Lifecycle was changed to `add -> set/{uuid}`.
5. Empty `POST /api/auth/group/add` returned HTTP 200, but no UUID was exposed to continue safely.
6. No target group/user objects were created. Read-back showed only `admins` and `root`.
7. Safety gates were restored.

Evidence files:

- `docs/module04_controlled_write_*.txt`
- `docs/module04_controlled_write_retry_*.txt`
- `docs/module04_controlled_write_retry2_*.txt`
- `docs/module04_controlled_write_success_attempt_*.txt`
- `docs/module04_final_dry_run.txt`

## Idempotency Result

Read/plan idempotency works:

- Current live state: `admins`, `root`.
- Desired objects: `old_network_adm_grp`, `network_adm_grp`, `network_admin`.
- Repeated dry-runs produce the same CREATE plan without changing live state.

Write idempotency is not claimed because the write schema is blocked.

## Rollback Result

Rollback logic is implemented for objects created by the current run only, using UUID/name verification. During controlled testing no managed objects were created, so no rollback delete was required.

## Business Decision Required

Privilege assignment cannot be completed safely until a human decision is made for the unsafe legacy privileges:

- Approve specific broader OPNsense equivalents, or
- Remove/replace denied legacy privileges in the source data, or
- Define a new OPNsense-native privilege model for these groups.

## Final Answer

Can Module 04 provision supported users/groups/privileges on fresh OPNsense without manual WebGUI configuration?

**Not yet.** It can perform read-only discovery and generate the correct desired-state plan. It cannot safely perform unattended production provisioning until the OPNsense auth write schema is verified and the unsafe privilege mapping decisions are resolved.
