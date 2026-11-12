# Module 05 API Schema Evidence - Gateway Groups

## Scope

Module 05 is limited to OPNsense gateway group schema discovery and planning. No production gateway group was created, updated, or deleted during this phase.

## Evidence Sources

- Official OPNsense API reference: `https://docs.opnsense.org/development/api.html`
- Official OPNsense 26.7 release notes: gateway groups moved to MVC/API.
- OPNsense source: `OPNsense/Routing/Api/GroupSettingsController.php`
- Live read-only API samples saved under `docs/api_samples/`.

## READ

Endpoint: `/api/routing/group_settings/search`

Method: `GET` verified live. The endpoint returned `current`, `rowCount`, `rows`, and `total`. Current gateway group row count: `0`.

Endpoint: `/api/routing/group_settings/get`

Method: `GET` verified live. The endpoint returned a `gateway_group` template.

## CREATE

Endpoint: `/api/routing/group_settings/add`

Method: `POST`

Payload monad: `gateway_group`

Planned temporary payload:

```json
{
  "gateway_group": {
    "name": "__OPNSENSE_AUTOMATION_TEST_GATEWAY_GROUP__",
    "descr": "Temporary schema verification object; safe to delete",
    "trigger": "down",
    "poolopts": "",
    "item": "WAN_DHCP",
    "item2": "OPT1_DHCP"
  }
}
```

Evidence: OPNsense `GroupSettingsController::addAction()` calls `addBase('gateway_group', 'gateway_group')`. Live `get` template exposes `gateway_group` fields `name`, `descr`, `trigger`, `poolopts`, `item`, `item2`, `item3`, `item4`, and `item5`.

Confidence: `MEDIUM-HIGH`. Endpoint and model monad are source-confirmed. Payload is template-derived and still requires controlled live temporary-object verification before production migration writes.

## UPDATE

Endpoint: `/api/routing/group_settings/set/{uuid}`

Method: `POST`

Payload monad: `gateway_group`

Evidence: OPNsense `GroupSettingsController::setAction($uuid = null)` calls `setBase('gateway_group', 'gateway_group', $uuid)`.

Confidence: `MEDIUM-HIGH`. Requires controlled live read-back on a temporary object before production writes.

## DELETE

Endpoint: `/api/routing/group_settings/del/{uuid}`

Method: `POST`

Evidence: OPNsense `GroupSettingsController::delAction($uuids)` deletes via `delBase('gateway_group', $uuids)` after checking whether the gateway group is referenced elsewhere.

Confidence: `HIGH` for endpoint and behavior. Deletion can fail if the group is in use, which is why schema verification must use a temporary unreferenced object.

## APPLY

Endpoint: `/api/routing/group_settings/reconfigure`

Method: `POST`

Evidence: OPNsense `GroupSettingsController::reconfigureAction()` runs `interface routes configure` and returns `{"status":"ok"}` on POST.

Confidence: `HIGH` for endpoint and route reconfiguration behavior.

## Known Side Effects

- Gateway group reconfiguration touches routing, so only temporary schema tests are permitted in this phase.
- Deleting a gateway group that is referenced by other configuration can raise a backend validation error.

## Rollback Behavior

Rollback is deterministic for temporary schema objects:

1. Search for the temporary object name.
2. Delete the temporary object UUID if present.
3. Call `/api/routing/group_settings/reconfigure`.
4. Verify the temporary object is absent.

## Idempotency Considerations

The production migration must key gateway groups by UUID after a name-based pre-flight lookup. The name is the desired-state identity; UUID is the API update/delete identity.

## Phase 2A Controlled Live Verification Result

Status: `BLOCKED_BY_INVALID_TEST_OBJECT_NAME`

A controlled create request was attempted for the exact required temporary object name `__OPNSENSE_AUTOMATION_TEST_GATEWAY_GROUP__`. OPNsense rejected it with schema validation because gateway group names must contain only `a-zA-Z0-9_` and be fewer than 32 characters. The requested exact name is too long.

Final live read-back confirmed that no temporary object was created, no production gateway groups exist, and `WAN_DHCP` / `OPT1_DHCP` remain present. The verifier now performs this name validation before future POST attempts.

Next required decision: approve a shorter valid temporary object name before rerunning full create/read/update/delete lifecycle verification.

## Phase 2A Retry Controlled Live Verification Result

Status: `VERIFIED_TEMPORARY_LIFECYCLE`

The approved temporary gateway group `OPN_AUTO_TEST_GW_GROUP` completed the full live lifecycle:

1. Pre-flight read-back confirmed no existing test object.
2. Create succeeded with returned UUID `1cedf845-9494-4c03-8270-87949ac6e540`.
3. Reconfigure after create returned `status=ok`.
4. Read-back after create confirmed exactly one temporary object.
5. Update succeeded by changing only `descr`.
6. Reconfigure after update returned `status=ok`.
7. Read-back after update confirmed the same UUID and changed description.
8. Delete succeeded for the verified UUID/name pair.
9. Reconfigure after delete returned `status=ok`.
10. Final read-back confirmed the temporary object was removed.

Production gateway groups were unchanged. `WAN_DHCP` and `OPT1_DHCP` remained present. Production migration writes remain blocked by `gateway_group_approved=false`.

## Phase 2B Production Dry-Run

Module 05 now derives the production desired state from pfSense Module 05 and pfSense `config.ini`. Desired groups are `100MTATA_Th_40MAIRTEL` with sequence `12` and `40MAIRTEL_Th_100MTATA` with sequence `21`, both using trigger `down`. Live OPNsense currently has no gateway groups, so the dry-run plans CREATE for both groups. Production writes remain blocked by `dry_run=true`, `api.read_only=true`, and `gateway_group_approved=false`.
