# Module 04 - pfSense to OPNsense Analysis

## 1. pfSense source module

Reference file: `pfsense/Current_Script/libs/a_04_groupsAndUserManager.py`.

## 2. Business purpose

Create local administrative groups, assign privileges, and create local users used by later automation and operator access.

## 3. Original workflow

The pfSense script opens System > User Manager group and user pages, creates groups from workbook data, selects all privileges, removes configured denied privileges, then creates users and assigns groups.

## 4. Inputs

Workbook sheets: `usergroups_previliges`, `users`.

## 5. Outputs

Local groups, privilege assignments, and local users.

## 6. Dependencies

Requires management/API access from Module 01 and stable network/WebGUI from Module 02.

## 7. pfSense implementation mechanism

Selenium-only GUI workflow using `system_groupmanager.php`, `system_groupmanager_addprivs.php`, and `system_usermanager.php`.

## 8. OPNsense equivalent

OPNsense exposes auth discovery through `/api/auth/group/search`, `/api/auth/user/search`, `/api/auth/group/get`, and `/api/auth/user/get`.

## 9. API availability

Read endpoints verified live. Write endpoints are not verified and remain disabled.

## 10. API confidence

Read confidence: high. Write confidence: unverified.

## 11. Migration differences

OPNsense privilege identities are API keys such as `page-all`, while pfSense data stores privilege display text. Privilege mapping is therefore required before safe writes.

## 12. Idempotency strategy

Discover current users/groups by stable name, compare desired workbook state, create only missing objects or update approved managed fields after write path verification.

## 13. Conflict handling

Missing referenced groups, duplicate users, and unmapped privileges are reported in dry-run output. Passwords are not logged.

## 14. Dry-run behavior

Current Module 04 builds a desired-state plan and performs no writes while `dry_run=true` or `api.read_only=true`.

## 15. Verification strategy

Read back group/user search results and compare names, group memberships, and privilege mappings.

## 16. Rollback considerations

Do not delete users/groups automatically. Rollback should only remove objects explicitly created by automation and only after confirming they are unmanaged by operators.

## 17. Implementation decision

Implemented read-only discovery and dry-run planning. Live writes are blocked until auth create/update payloads are verified and `user_manager_approved=true` is explicitly set.
