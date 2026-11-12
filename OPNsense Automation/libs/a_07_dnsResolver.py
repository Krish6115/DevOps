import copy

from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import ModuleResult, build_context, redact, require_api, verified_endpoint_note

MODULE_NAME = "07_dns_resolver"
UNBOUND_GET_ENDPOINT = "/api/unbound/settings/get"
UNBOUND_SET_ENDPOINT = "/api/unbound/settings/set"
UNBOUND_RECONFIGURE_ENDPOINT = "/api/unbound/service/reconfigure"


def _selected_keys(options):
    if not isinstance(options, dict):
        return []
    return sorted([key for key, value in options.items() if isinstance(value, dict) and str(value.get("selected", "0")) in ("1", "true", "True")])


def _set_selected(options, selected):
    result = copy.deepcopy(options) if isinstance(options, dict) else {}
    selected = set(selected)
    for key, value in result.items():
        if isinstance(value, dict):
            value["selected"] = 1 if key in selected else 0
    return result


def _desired_state(config, general):
    active = [config.lan_interface_id]
    outgoing = list(config.wan.ids) + [config.lan_interface_id]
    desired = {
        "enabled": "1",
        "active_interface": sorted(active),
        "outgoing_interface": sorted(outgoing),
        "regdhcp": "1",
        "regdhcpstatic": "1",
    }
    return desired


def _current_state(unbound_payload):
    unbound = unbound_payload.get("unbound", {}) if isinstance(unbound_payload, dict) else {}
    general = unbound.get("general", {}) if isinstance(unbound.get("general", {}), dict) else {}
    forwarding = unbound.get("forwarding", {}) if isinstance(unbound.get("forwarding", {}), dict) else {}
    return {
        "enabled": str(general.get("enabled", "")),
        "active_interface": _selected_keys(general.get("active_interface", {})),
        "outgoing_interface": _selected_keys(general.get("outgoing_interface", {})),
        "regdhcp": str(general.get("regdhcp", "")),
        "regdhcpstatic": str(general.get("regdhcpstatic", "")),
        "forwarding_enabled": str(forwarding.get("enabled", "")) if "forwarding" in unbound else "UNSUPPORTED_BY_SCHEMA",
    }


def _build_payload(unbound_payload, desired):
    payload = {
        "unbound": {
            "general": {
                "enabled": desired.get("enabled", "1"),
                "active_interface": ",".join(desired.get("active_interface", [])),
                "outgoing_interface": ",".join(desired.get("outgoing_interface", [])),
                "regdhcp": desired.get("regdhcp", "0"),
                "regdhcpstatic": desired.get("regdhcpstatic", "0"),
            },
            "forwarding": {
                "enabled": desired.get("forwarding_enabled", "1"),
            },
        }
    }
    return payload



def build_dns_resolver_plan(config, unbound_payload):
    general = unbound_payload.get("unbound", {}).get("general", {}) if isinstance(unbound_payload, dict) else {}
    desired = _desired_state(config, general)
    current = _current_state(unbound_payload)
    if current.get("forwarding_enabled") != "UNSUPPORTED_BY_SCHEMA":
        desired["forwarding_enabled"] = "1"
    conflicts = []
    warnings = []
    if not general:
        conflicts.append({"type": "missing_unbound_general", "message": "Unbound general settings schema was not returned."})
    for iface in desired["active_interface"] + desired["outgoing_interface"]:
        if iface not in general.get("active_interface", {}) and iface not in general.get("outgoing_interface", {}):
            conflicts.append({"type": "missing_interface_option", "interface": iface})
    if current["forwarding_enabled"] == "UNSUPPORTED_BY_SCHEMA":
        warnings.append({"type": "legacy_forwarding_not_in_schema", "message": "pfSense forwarding checkbox has no matching field in the live OPNsense Unbound schema."})
    changes = []
    for key, value in desired.items():
        if current.get(key) != value:
            changes.append({"field": key, "current": current.get(key), "desired": value})
    status = "BLOCKED_SCHEMA_VERIFICATION" if conflicts else ("NO_OP" if not changes else "DRY_RUN_READY")
    return {
        "status": status,
        "current_state": current,
        "desired_state": desired,
        "changes": changes,
        "conflicts": conflicts,
        "warnings": warnings,
        "payload": _build_payload(unbound_payload, desired) if not conflicts else None,
        "api_paths": {"get": UNBOUND_GET_ENDPOINT, "set": UNBOUND_SET_ENDPOINT, "reconfigure": UNBOUND_RECONFIGURE_ENDPOINT},
        "rollback_plan": "restore captured pre-write unbound payload, then reconfigure, after explicit write approval",
    }


def _production_approval_gate(config, conflicts):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not config.module_approvals.dns_resolver_approved:
        reasons.append("dns_resolver_approved is false")
    if conflicts:
        reasons.append("plan has conflicts")
    return {"allowed": (not config.dry_run) and (not config.api.read_only) and config.module_approvals.dns_resolver_approved and not conflicts, "reasons": reasons}


def _verify_noop(config, payload):
    return build_dns_resolver_plan(config, payload)["status"] == "NO_OP"


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for DNS Resolver discovery.")
    api = require_api(context)
    payload = api.get(UNBOUND_GET_ENDPOINT)
    plan = build_dns_resolver_plan(config, payload)
    plan["approval_gate"] = _production_approval_gate(config, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan
    if not plan["approval_gate"]["allowed"]:
        status = "DRY_RUN" if plan["status"] in ("DRY_RUN_READY", "NO_OP") else "BLOCKED_SCHEMA_VERIFICATION"
        if plan["status"] == "NO_OP":
            status = "PASS"
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(MODULE_NAME, status, False, "DNS Resolver plan generated; no writes performed.", {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(UNBOUND_GET_ENDPOINT)]})
    if plan["status"] == "NO_OP":
        return ModuleResult(MODULE_NAME, "PASS", False, "DNS Resolver already matches desired state.", {"plan": plan})
    before = payload
    api.post(UNBOUND_SET_ENDPOINT, plan["payload"])
    reconfigure = api.post(UNBOUND_RECONFIGURE_ENDPOINT, {})
    after = api.get(UNBOUND_GET_ENDPOINT)
    after_plan = build_dns_resolver_plan(config, after)
    if after_plan["status"] != "NO_OP":
        logger.error("module_verify_failed module=%s after_plan=%s", MODULE_NAME, redact(after_plan))
        return ModuleResult(MODULE_NAME, "FAIL", True, "DNS Resolver write completed but semantic read-back did not match desired state.", {"before": redact(before), "after_plan": redact(after_plan), "reconfigure": reconfigure})
    logger.info("module_complete module=%s status=PASS changed=True", MODULE_NAME)
    return ModuleResult(MODULE_NAME, "PASS", True, "DNS Resolver production write verified successfully.", {"before": redact(before), "after_plan": redact(after_plan), "reconfigure": reconfigure})


if __name__ == "__main__":
    print(run())
