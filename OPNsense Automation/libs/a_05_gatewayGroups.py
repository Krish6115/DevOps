from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import ModuleResult, build_context, require_api, verified_endpoint_note
from libs.gateway_identity import business_identities_for_gateway_order, resolve_all_gateway_identities
from libs.schema_verification import build_schema_gate, reject_production_name, rollback_plan


MODULE_NAME = "05_gateway_groups"
ROUTING_SEARCH_GATEWAY_ENDPOINT = "/api/routing/settings/search_gateway"
ROUTING_GET_ENDPOINT = "/api/routing/settings/get"
GATEWAY_GROUP_SEARCH_ENDPOINT = "/api/routing/group_settings/search"
GATEWAY_GROUP_GET_ENDPOINT = "/api/routing/group_settings/get"
GATEWAY_GROUP_ADD_ENDPOINT = "/api/routing/group_settings/add"
GATEWAY_GROUP_SET_ENDPOINT = "/api/routing/group_settings/set"
GATEWAY_GROUP_DEL_ENDPOINT = "/api/routing/group_settings/del"
GATEWAY_GROUP_RECONFIGURE_ENDPOINT = "/api/routing/group_settings/reconfigure"
MODULE05_SCHEMA_TEST_NAME = "OPN_AUTO_TEST_GW_GROUP"
GROUP_TIER_FIELDS = ["item", "item2", "item3", "item4", "item5"]


def _desired_gateway_groups(config, resolved_gateways):
    identities = business_identities_for_gateway_order(config)
    groups = []
    for index, name in enumerate(config.gateway_groups.names):
        seq = config.gateway_groups.seqs[index]
        members = []
        payload_fields = {}
        for member_index, tier_char in enumerate(list(seq)):
            if member_index >= len(identities):
                continue
            business_identity = identities[member_index]
            resolved = resolved_gateways.get(business_identity, {})
            runtime_name = resolved.get("runtime_name")
            tier = int(tier_char) if str(tier_char).isdigit() else None
            member = {
                "business_identity": business_identity,
                "runtime_name": runtime_name,
                "uuid": resolved.get("uuid"),
                "tier": str(tier_char),
            }
            members.append(member)
            if runtime_name and tier and 1 <= tier <= len(GROUP_TIER_FIELDS):
                payload_fields[GROUP_TIER_FIELDS[tier - 1]] = runtime_name
        payload = {
            "gateway_group": {
                "name": name,
                "descr": "Managed by OPNsense automation Module 05",
                "trigger": "down",
                "poolopts": "",
            }
        }
        for field in GROUP_TIER_FIELDS:
            payload["gateway_group"][field] = payload_fields.get(field, "")
        groups.append({
            "business_group_identity": name,
            "name": name,
            "trigger": "down",
            "poolopts": "",
            "members": members,
            "payload": payload,
            "expected_tier_fields": payload_fields,
        })
    return groups


def _current_group_rows(gateway_group_payload):
    if not isinstance(gateway_group_payload, dict):
        return []
    return gateway_group_payload.get("rows", []) or []


def _rows_by_name(rows):
    result = {}
    for row in rows:
        name = str(row.get("name", ""))
        if not name:
            continue
        result.setdefault(name, []).append(row)
    return result


def _current_tier_fields(row):
    return {field: str(row.get(field, "") or "") for field in GROUP_TIER_FIELDS}


def _managed_fields_match(row, desired):
    if str(row.get("trigger", "")) != desired["trigger"]:
        return False
    if str(row.get("poolopts", "") or "") != desired["poolopts"]:
        return False
    return _current_tier_fields(row) == {field: desired["expected_tier_fields"].get(field, "") for field in GROUP_TIER_FIELDS}


def _unexpected_members(row, desired):
    expected = {value for value in desired["expected_tier_fields"].values() if value}
    unexpected = []
    for field, value in _current_tier_fields(row).items():
        if value and value not in expected:
            unexpected.append({"field": field, "runtime_name": value})
    return unexpected


def _production_approval_gate(config, conflicts):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not config.module_approvals.gateway_group_approved:
        reasons.append("gateway_group_approved is false")
    if conflicts:
        reasons.append("plan has conflicts")
    return {
        "allowed": (not config.dry_run) and (not config.api.read_only) and config.module_approvals.gateway_group_approved and not conflicts,
        "reasons": reasons,
    }


def build_gateway_group_plan(config, gateway_payload, routing_payload=None, gateway_group_payload=None):
    resolution = resolve_all_gateway_identities(config, gateway_payload)
    desired_groups = _desired_gateway_groups(config, resolution["resolved"])
    current_rows = _current_group_rows(gateway_group_payload)
    current_by_name = _rows_by_name(current_rows)
    conflicts = []
    warnings = []
    diff = []

    if resolution["errors"]:
        for identity, message in resolution["errors"].items():
            conflicts.append({"type": "gateway_resolution", "identity": identity, "message": message})

    desired_names = [group["name"] for group in desired_groups]
    if len(set(name.lower() for name in desired_names)) != len(desired_names):
        conflicts.append({"type": "duplicate_desired_group_identity", "names": desired_names})

    identities = business_identities_for_gateway_order(config)
    for group in desired_groups:
        if len(group["members"]) != len(identities):
            conflicts.append({"type": "invalid_tier_sequence", "group": group["name"], "message": "tier sequence does not match gateway count"})
        if any(not member.get("runtime_name") for member in group["members"]):
            conflicts.append({"type": "unresolved_member", "group": group["name"], "message": "one or more members did not resolve to a runtime gateway"})
        if any(member.get("tier") not in ["0", "1", "2", "3", "4", "5"] for member in group["members"]):
            conflicts.append({"type": "invalid_tier", "group": group["name"], "message": "gateway tiers must be 0-5"})

        matches = current_by_name.get(group["name"], [])
        if len(matches) > 1:
            conflicts.append({"type": "duplicate_group_identity", "group": group["name"], "count": len(matches)})
            diff.append({"group": group["name"], "decision": "CONFLICT", "reason": "multiple current groups share desired name"})
            continue
        if not matches:
            diff.append({
                "group": group["name"],
                "business_group_identity": group["business_group_identity"],
                "decision": "CREATE",
                "runtime_uuid": None,
                "payload": group["payload"],
                "resolved_members": group["members"],
            })
            continue
        row = matches[0]
        unexpected = _unexpected_members(row, group)
        if unexpected:
            conflicts.append({"type": "unexpected_unmanaged_member", "group": group["name"], "members": unexpected})
        decision = "NO_OP" if _managed_fields_match(row, group) and not unexpected else "UPDATE"
        diff.append({
            "group": group["name"],
            "business_group_identity": group["business_group_identity"],
            "decision": decision,
            "runtime_uuid": row.get("uuid"),
            "current_managed_fields": {"trigger": row.get("trigger"), "poolopts": row.get("poolopts", ""), "tiers": _current_tier_fields(row)},
            "desired_managed_fields": {"trigger": group["trigger"], "poolopts": group["poolopts"], "tiers": {field: group["expected_tier_fields"].get(field, "") for field in GROUP_TIER_FIELDS}},
            "payload": group["payload"],
            "resolved_members": group["members"],
        })

    gate = _production_approval_gate(config, conflicts)
    status = "BLOCKED" if conflicts else "PLANNED"
    if diff and all(item["decision"] == "NO_OP" for item in diff) and not conflicts:
        status = "NO_OP"
    return {
        "status": status,
        "pfSense_intent": {
            "source": "pfSense Module 05 config.ini + a_05_createGatewayGroups.py",
            "trigger": "down",
            "gateway_group_names": list(config.gateway_groups.names),
            "gateway_group_sequences": list(config.gateway_groups.seqs),
        },
        "gateway_resolution": resolution,
        "desired_groups": desired_groups,
        "current_groups": current_rows,
        "current_group_count": len(current_rows),
        "diff": diff,
        "conflicts": conflicts,
        "warnings": warnings,
        "approval_gate": gate,
        "api_paths": {
            "gateway_search": ROUTING_SEARCH_GATEWAY_ENDPOINT,
            "routing_get": ROUTING_GET_ENDPOINT,
            "gateway_group_search": GATEWAY_GROUP_SEARCH_ENDPOINT,
            "gateway_group_get_template": GATEWAY_GROUP_GET_ENDPOINT,
            "gateway_group_create": GATEWAY_GROUP_ADD_ENDPOINT,
            "gateway_group_update": GATEWAY_GROUP_SET_ENDPOINT + "/{uuid}",
            "gateway_group_delete": GATEWAY_GROUP_DEL_ENDPOINT + "/{uuid}",
            "routing_reconfigure": GATEWAY_GROUP_RECONFIGURE_ENDPOINT,
        },
        "write_sequence": ["snapshot", "write", "reconfigure", "read_back", "verify"],
        "rollback_plan": {
            "create_failure": "delete newly-created group only when UUID/name match desired production identity; otherwise stop for manual review",
            "update_failure": "restore captured pre-update payload for the same UUID/name only when routing impact is acceptable; otherwise stop for manual review",
            "reconfigure_failure": "do not continue; capture state and require manual routing review",
            "readback_failure": "classify as PARTIAL_SUCCESS and require manual review before dependent modules",
        },
    }


def build_gateway_group_schema_verification_plan(config, gateway_payload, test_object_name=MODULE05_SCHEMA_TEST_NAME):
    resolution = resolve_all_gateway_identities(config, gateway_payload)
    production_names = list(config.gateway_groups.names)
    conflicts = reject_production_name(test_object_name, production_names, "gateway_group")
    if resolution["errors"]:
        for identity, message in resolution["errors"].items():
            conflicts.append({"type": "gateway_resolution", "identity": identity, "message": message})
    identities = business_identities_for_gateway_order(config)
    payload = {"gateway_group": {"name": test_object_name, "descr": "Temporary schema verification object; safe to delete", "trigger": "down", "poolopts": ""}}
    for index, identity in enumerate(identities, start=1):
        resolved = resolution["resolved"].get(identity, {})
        runtime_name = resolved.get("runtime_name")
        if runtime_name:
            payload["gateway_group"]["item" if index == 1 else "item" + str(index)] = runtime_name
    gate = build_schema_gate(config, config.module_approvals.gateway_group_schema_verification_approved, conflicts, "gateway_group_schema_verification_approved")
    return {
        "status": "READY" if gate["allowed"] else "BLOCKED",
        "test_object_name": test_object_name,
        "temporary_object_only": True,
        "payload": payload,
        "stable_identity": "uuid returned by add/search; name used only for pre-flight lookup",
        "endpoints": {
            "search": {"method": "GET_OR_POST", "path": GATEWAY_GROUP_SEARCH_ENDPOINT},
            "get": {"method": "GET", "path": GATEWAY_GROUP_GET_ENDPOINT + "/{uuid}"},
            "create": {"method": "POST", "path": GATEWAY_GROUP_ADD_ENDPOINT},
            "update": {"method": "POST", "path": GATEWAY_GROUP_SET_ENDPOINT + "/{uuid}"},
            "delete": {"method": "POST", "path": GATEWAY_GROUP_DEL_ENDPOINT + "/{uuid}"},
            "apply": {"method": "POST", "path": GATEWAY_GROUP_RECONFIGURE_ENDPOINT},
        },
        "rollback": rollback_plan(GATEWAY_GROUP_DEL_ENDPOINT + "/{uuid}", GATEWAY_GROUP_RECONFIGURE_ENDPOINT),
        "conflicts": conflicts,
        "approval_gate": gate,
    }

def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for gateway group discovery.")
    api = require_api(context)
    gateway_payload = api.get(ROUTING_SEARCH_GATEWAY_ENDPOINT)
    routing_payload = api.get(ROUTING_GET_ENDPOINT)
    gateway_group_payload = api.get(GATEWAY_GROUP_SEARCH_ENDPOINT)
    plan = build_gateway_group_plan(config, gateway_payload, routing_payload, gateway_group_payload)
    context.validation_results[MODULE_NAME] = plan

    if not plan["approval_gate"]["allowed"]:
        status = "DRY_RUN" if config.dry_run or config.api.read_only else "BLOCKED"
        if plan["status"] == "NO_OP":
            status = "PASS"
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(
            MODULE_NAME, status, False,
            "Gateway group production dry-run generated; no writes performed.",
            {"plan": plan, "verified_endpoints": [
                verified_endpoint_note(ROUTING_SEARCH_GATEWAY_ENDPOINT),
                verified_endpoint_note(ROUTING_GET_ENDPOINT),
                verified_endpoint_note(GATEWAY_GROUP_SEARCH_ENDPOINT),
            ]},
        )

    # Gate open: production write path
    if plan["conflicts"]:
        logger.error("module_blocked module=%s conflicts=%s", MODULE_NAME, plan["conflicts"])
        return ModuleResult(MODULE_NAME, "BLOCKED", False, "Gateway group plan has unresolved conflicts.", {"plan": plan})

    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "Gateway groups already match desired configuration.", {"plan": plan})

    changed = False
    write_results = []
    try:
        for item in plan["diff"]:
            decision = item["decision"]
            name = item["group"]
            payload = item["payload"]
            if decision == "NO_OP":
                write_results.append({"group": name, "decision": "NO_OP"})
            elif decision == "CREATE":
                logger.info("gateway_group_create group=%s", name)
                resp = api.post(GATEWAY_GROUP_ADD_ENDPOINT, payload)
                changed = True
                write_results.append({"group": name, "decision": "CREATE", "response": resp})
            elif decision == "UPDATE":
                uuid = item.get("runtime_uuid")
                if not uuid:
                    return ModuleResult(MODULE_NAME, "FAIL", False, f"UPDATE for {name} has no UUID.", {"plan": plan})
                logger.info("gateway_group_update group=%s uuid=%s", name, uuid)
                resp = api.post(GATEWAY_GROUP_SET_ENDPOINT + "/" + uuid, payload)
                changed = True
                write_results.append({"group": name, "decision": "UPDATE", "uuid": uuid, "response": resp})
        reconfigure_resp = api.post(GATEWAY_GROUP_RECONFIGURE_ENDPOINT, {})
        logger.info("gateway_group_reconfigure result=%s", reconfigure_resp)
        after_payload = api.get(GATEWAY_GROUP_SEARCH_ENDPOINT)
        after_gw = api.get(ROUTING_SEARCH_GATEWAY_ENDPOINT)
        verify_plan = build_gateway_group_plan(config, after_gw, routing_payload, after_payload)
        context.validation_results[MODULE_NAME] = verify_plan
        if verify_plan["status"] == "NO_OP" or all(i["decision"] == "NO_OP" for i in verify_plan["diff"]):
            logger.info("module_complete module=%s status=PASS changed=%s", MODULE_NAME, changed)
            return ModuleResult(MODULE_NAME, "PASS", changed, "Gateway groups written and verified.", {"write_results": write_results, "verify_plan": verify_plan})
        logger.error("module_verify_failed module=%s", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "FAIL", changed, "Gateway groups written but read-back verification failed.", {"write_results": write_results, "verify_plan": verify_plan})
    except Exception as exc:
        logger.error("module_write_failed module=%s error=%s", MODULE_NAME, exc)
        return ModuleResult(MODULE_NAME, "FAIL", changed, f"Gateway group write failed: {exc}", {"write_results": write_results})


if __name__ == "__main__":
    print(run())
