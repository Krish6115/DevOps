import copy
import json

from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import ModuleResult, build_context, redact, require_api, verified_endpoint_note
from libs.gateway_identity import business_identities_for_gateway_order, resolve_all_gateway_identities
from libs.schema_verification import build_schema_gate, reject_production_name, rollback_plan


MODULE_NAME = "06_gateway_monitor_ips"
ROUTING_SEARCH_GATEWAY_ENDPOINT = "/api/routing/settings/search_gateway"
ROUTING_GET_GATEWAY_ENDPOINT = "/api/routing/settings/get_gateway"
ROUTING_ADD_GATEWAY_ENDPOINT = "/api/routing/settings/add_gateway"
ROUTING_SET_GATEWAY_ENDPOINT = "/api/routing/settings/set_gateway"
ROUTING_DEL_GATEWAY_ENDPOINT = "/api/routing/settings/del_gateway"
ROUTING_RECONFIGURE_ENDPOINT = "/api/routing/settings/reconfigure"
MODULE06_SCHEMA_TEST_NAME = "__OPNSENSE_AUTOMATION_TEST_GATEWAY__"


MONITOR_ENABLED = "0"
MONITOR_DISABLED = "1"


def _gateway_item_from_detail(detail_payload):
    if not isinstance(detail_payload, dict):
        return {}
    item = detail_payload.get("gateway_item", {})
    return item if isinstance(item, dict) else {}


def _selected_key(options):
    if not isinstance(options, dict):
        return options
    for key, value in options.items():
        if isinstance(value, dict) and str(value.get("selected", "0")) in ("1", "true", "True"):
            return key
    return ""


def _string(value):
    if value is None:
        return ""
    return str(value)


def _gateway_detail_for(detail_payloads, runtime_name):
    if not isinstance(detail_payloads, dict) or not runtime_name:
        return {}
    return _gateway_item_from_detail(detail_payloads.get(runtime_name, {}))


def _desired_monitor_map(config, resolved_gateways, gateway_detail_payloads=None):
    desired = []
    identities = business_identities_for_gateway_order(config)
    for index, business_identity in enumerate(identities):
        monitor_ip = config.gateways.monitor_ips[index] if index < len(config.gateways.monitor_ips) else ""
        resolved = resolved_gateways.get(business_identity, {})
        runtime_name = resolved.get("runtime_name")
        detail = _gateway_detail_for(gateway_detail_payloads, runtime_name)
        row = resolved.get("row", {})
        current_monitor = detail.get("monitor", row.get("monitor", ""))
        monitor_disable = detail.get("monitor_disable", row.get("monitor_disable"))
        desired.append({
            "business_identity": business_identity,
            "runtime_name": runtime_name,
            "uuid": resolved.get("uuid"),
            "interface": resolved.get("interface"),
            "selected_interface": _selected_key(detail.get("interface")),
            "ipprotocol": resolved.get("ipprotocol"),
            "selected_ipprotocol": _selected_key(detail.get("ipprotocol")),
            "dynamic": resolved.get("dynamic"),
            "gateway": resolved.get("gateway"),
            "desired_monitor_ip": monitor_ip,
            "desired_monitor_disable": MONITOR_ENABLED if monitor_ip else MONITOR_DISABLED,
            "current_monitor_ip": _string(current_monitor),
            "monitor_disabled": _string(monitor_disable),
            "detail_available": bool(detail),
            "detail_gateway_item": detail,
        })
    return desired


def _managed_state(item):
    return {
        "monitor": item.get("current_monitor_ip", ""),
        "monitor_disable": item.get("monitor_disabled", ""),
    }


def _desired_state(item):
    return {
        "monitor": item.get("desired_monitor_ip", ""),
        "monitor_disable": item.get("desired_monitor_disable", MONITOR_DISABLED),
    }


def _build_set_payload(detail_gateway_item, desired_monitor_ip, desired_monitor_disable):
    payload_item = copy.deepcopy(detail_gateway_item) if isinstance(detail_gateway_item, dict) else {}
    if isinstance(payload_item.get("interface"), dict):
        payload_item["interface"] = _selected_key(payload_item["interface"])
    if isinstance(payload_item.get("ipprotocol"), dict):
        payload_item["ipprotocol"] = _selected_key(payload_item["ipprotocol"])
    payload_item["monitor"] = desired_monitor_ip
    payload_item["monitor_disable"] = desired_monitor_disable
    return {"gateway_item": payload_item}



def _classify_monitor_change(item, conflicts, warnings):
    if not item.get("runtime_name"):
        return "CONFLICT"
    if not item.get("desired_monitor_ip"):
        conflicts.append({"type": "missing_monitor_ip", "identity": item["business_identity"]})
        return "CONFLICT"
    if not item.get("detail_available"):
        conflicts.append({"type": "missing_gateway_detail", "gateway": item.get("runtime_name"), "message": "get_gateway detail is required before monitor diff can be trusted"})
        return "CONFLICT"
    current_monitor = item.get("current_monitor_ip", "")
    desired_monitor = item.get("desired_monitor_ip", "")
    current_disable = item.get("monitor_disabled", "")
    desired_disable = item.get("desired_monitor_disable", MONITOR_ENABLED)
    if current_monitor and current_monitor != desired_monitor:
        conflicts.append({
            "type": "unexpected_existing_monitor",
            "gateway": item.get("runtime_name"),
            "current_monitor_ip": current_monitor,
            "desired_monitor_ip": desired_monitor,
            "message": "Existing non-empty monitor differs from desired state; refusing blind overwrite in dry-run planner.",
        })
        return "CONFLICT"
    if current_monitor == desired_monitor and current_disable == desired_disable:
        return "NO_OP"
    if item.get("dynamic") is True:
        warnings.append({
            "type": "unverified_dynamic_persistence",
            "gateway": item.get("runtime_name"),
            "message": "Gateway is DHCP/dynamic. API schema exposes monitor fields, but persistence after DHCP/gateway refresh is not verified by read-only checks.",
        })
        return "UNVERIFIED_DYNAMIC_PERSISTENCE"
    return "CHANGE"


def build_gateway_monitor_plan(config, gateway_payload, gateway_detail_payloads=None):
    resolution = resolve_all_gateway_identities(config, gateway_payload)
    desired = _desired_monitor_map(config, resolution["resolved"], gateway_detail_payloads)
    conflicts = []
    warnings = []
    if resolution["errors"]:
        for identity, message in resolution["errors"].items():
            conflicts.append({"type": "gateway_resolution", "identity": identity, "message": message})

    diff = []
    for item in desired:
        decision = _classify_monitor_change(item, conflicts, warnings)
        current_state = _managed_state(item)
        desired_state = _desired_state(item)
        payload = None
        if decision in ("CHANGE", "UNVERIFIED_DYNAMIC_PERSISTENCE"):
            payload = _build_set_payload(item.get("detail_gateway_item", {}), item.get("desired_monitor_ip", ""), item.get("desired_monitor_disable", MONITOR_ENABLED))
        diff.append({
            "gateway": item.get("runtime_name"),
            "business_identity": item.get("business_identity"),
            "uuid": item.get("uuid"),
            "dynamic": item.get("dynamic"),
            "decision": decision,
            "current_state": current_state,
            "desired_state": desired_state,
            "payload": payload,
            "rollback": {
                "gateway": item.get("runtime_name"),
                "restore_monitor": current_state["monitor"],
                "restore_monitor_disable": current_state["monitor_disable"],
                "endpoint": ROUTING_SET_GATEWAY_ENDPOINT + "/" + str(item.get("uuid")),
                "requires_name_uuid_match": True,
            } if item.get("uuid") else None,
        })

    if conflicts:
        status = "BLOCKED"
    elif any(row["decision"] == "UNVERIFIED_DYNAMIC_PERSISTENCE" for row in diff):
        status = "UNVERIFIED_DYNAMIC_PERSISTENCE"
    elif any(row["decision"] == "CHANGE" for row in diff):
        status = "PLANNED"
    else:
        status = "NO_OP"

    approved = (not config.dry_run) and (not config.api.read_only) and config.module_approvals.gateway_monitor_approved
    return {
        "status": status,
        "gateway_resolution": resolution,
        "desired_monitors": desired,
        "diff": diff,
        "conflicts": conflicts,
        "warnings": warnings,
        "approval_gate": {
            "allowed": approved and status == "PLANNED",
            "reasons": [reason for reason in [
                "dry_run is enabled" if config.dry_run else "",
                "api.read_only is enabled" if config.api.read_only else "",
                "gateway_monitor_approved is false" if not config.module_approvals.gateway_monitor_approved else "",
                "plan has conflicts" if conflicts else "",
                "dynamic DHCP gateway monitor persistence is unverified" if status == "UNVERIFIED_DYNAMIC_PERSISTENCE" else "",
                "gateway monitor production write not implemented in this checkpoint",
            ] if reason],
        },
        "api_paths": {
            "gateway_search": ROUTING_SEARCH_GATEWAY_ENDPOINT,
            "gateway_template": ROUTING_GET_GATEWAY_ENDPOINT,
            "gateway_get_by_uuid_or_name": ROUTING_GET_GATEWAY_ENDPOINT + "/{uuid_or_name}",
            "gateway_set": ROUTING_SET_GATEWAY_ENDPOINT + "/{uuid}",
            "routing_reconfigure": ROUTING_RECONFIGURE_ENDPOINT,
        },
        "write_sequence_design": ["snapshot", "set_gateway", "reconfigure", "read_back", "verify", "rollback_if_safe"],
        "acceptance_blocker": "Persistence and semantic correctness for DHCP/dynamic gateways cannot be proven without an approved controlled write plus DHCP/gateway refresh test.",
    }


def _production_gateway_names(config):
    names = set(config.gateways.names)
    for rule in config.gateway_identities.values():
        if rule.configured_name:
            names.add(rule.configured_name)
        if rule.expected_runtime_name:
            names.add(rule.expected_runtime_name)
    return names


def build_gateway_monitor_schema_verification_plan(config, gateway_payload, test_gateway_name=MODULE06_SCHEMA_TEST_NAME):
    resolution = resolve_all_gateway_identities(config, gateway_payload)
    production_names = _production_gateway_names(config)
    conflicts = reject_production_name(test_gateway_name, production_names, "gateway")
    dynamic_gateways = []
    for identity, resolved in resolution["resolved"].items():
        row = resolved.get("row", {})
        if row.get("dynamic") is True or row.get("gateway", "") == "":
            dynamic_gateways.append(resolved.get("runtime_name"))
    if dynamic_gateways:
        conflicts.append({
            "type": "dynamic_gateway_ambiguity",
            "gateways": dynamic_gateways,
            "message": "Live WAN_DHCP/OPT1_DHCP are DHCP/dynamic gateways; production monitor update requires explicit approval and persistence verification.",
        })
    if resolution["errors"]:
        for identity, message in resolution["errors"].items():
            conflicts.append({"type": "gateway_resolution", "identity": identity, "message": message})
    payload = {
        "gateway_item": {
            "name": test_gateway_name,
            "interface": "wan",
            "ipprotocol": "inet",
            "gateway": "<temporary_nonproduction_gateway_ip_to_be_approved>",
            "monitor": "<temporary_monitor_ip_to_be_approved>",
            "monitor_disable": "0",
            "descr": "Temporary schema verification object; safe to delete",
        }
    }
    gate = build_schema_gate(config, config.module_approvals.gateway_monitor_schema_verification_approved, conflicts, "gateway_monitor_schema_verification_approved")
    return {
        "status": "READY" if gate["allowed"] else "BLOCKED",
        "test_gateway_name": test_gateway_name,
        "temporary_object_preferred": True,
        "production_gateways_modified": False,
        "payload": payload,
        "observed_dynamic_gateways": dynamic_gateways,
        "endpoints": {
            "search": {"method": "GET", "path": ROUTING_SEARCH_GATEWAY_ENDPOINT},
            "get": {"method": "GET", "path": ROUTING_GET_GATEWAY_ENDPOINT + "/{uuid_or_name}"},
            "create": {"method": "POST", "path": ROUTING_ADD_GATEWAY_ENDPOINT},
            "update": {"method": "POST", "path": ROUTING_SET_GATEWAY_ENDPOINT + "/{uuid}"},
            "delete": {"method": "POST", "path": ROUTING_DEL_GATEWAY_ENDPOINT + "/{uuid}"},
            "apply": {"method": "POST", "path": ROUTING_RECONFIGURE_ENDPOINT},
        },
        "rollback": rollback_plan(ROUTING_DEL_GATEWAY_ENDPOINT + "/{uuid}", ROUTING_RECONFIGURE_ENDPOINT),
        "conflicts": conflicts,
        "approval_gate": gate,
    }


def _fetch_gateway_details(api, resolution):
    details = {}
    for resolved in resolution.get("resolved", {}).values():
        runtime_name = resolved.get("runtime_name")
        uuid = resolved.get("uuid") or runtime_name
        if runtime_name and uuid:
            details[runtime_name] = api.get(ROUTING_GET_GATEWAY_ENDPOINT + "/" + str(uuid))
    return details


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for gateway monitor discovery.")
    api = require_api(context)
    gateway_payload = api.get(ROUTING_SEARCH_GATEWAY_ENDPOINT)
    api.get(ROUTING_GET_GATEWAY_ENDPOINT)
    initial_resolution = resolve_all_gateway_identities(config, gateway_payload)
    gateway_details = _fetch_gateway_details(api, initial_resolution)
    plan = build_gateway_monitor_plan(config, gateway_payload, gateway_details)
    context.validation_results[MODULE_NAME] = plan
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "Gateway monitor IPs already match desired configuration.", {"plan": redact(plan)})

    if not plan["approval_gate"]["allowed"]:
        status = "DRY_RUN" if config.dry_run or config.api.read_only else "BLOCKED"
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(MODULE_NAME, status, False, "Gateway monitor IP plan generated; no writes performed.", {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(ROUTING_SEARCH_GATEWAY_ENDPOINT), verified_endpoint_note(ROUTING_GET_GATEWAY_ENDPOINT), verified_endpoint_note(ROUTING_GET_GATEWAY_ENDPOINT + "/{uuid_or_name}")]})

    # Approved write execution
    changed = False
    for item in plan.get("diff", []):
        if item.get("decision") in ("CHANGE", "UNVERIFIED_DYNAMIC_PERSISTENCE") and item.get("payload") and item.get("uuid"):
            logger.info("Setting gateway monitor for gateway %s (uuid %s)", item["gateway"], item["uuid"])
            set_res = api.post(ROUTING_SET_GATEWAY_ENDPOINT + "/" + str(item["uuid"]), item["payload"])
            logger.info("set_gateway response: %s", set_res)
            changed = True

    if changed:
        reconf_res = api.post(ROUTING_RECONFIGURE_ENDPOINT, {})
        logger.info("routing reconfigure response: %s", reconf_res)

    return ModuleResult(MODULE_NAME, "PASS", changed, "Gateway monitor IPs updated successfully.", {"plan": redact(plan)})



if __name__ == "__main__":
    print(run())
