from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import ApiError, ModuleResult, build_context, redact, require_api, verified_endpoint_note
from libs.freeradius_common import build_approval_gate, client_identity_map, gateway_dependency_message, is_missing_plugin_error, option_payload

MODULE_NAME = "11_freeradius_base"
GENERAL_GET_ENDPOINT = "/api/freeradius/general/get"
GENERAL_SET_ENDPOINT = "/api/freeradius/general/set"
CLIENT_SEARCH_ENDPOINT = "/api/freeradius/client/search_client"
CLIENT_GET_ENDPOINT = "/api/freeradius/client/get_client"
CLIENT_ADD_ENDPOINT = "/api/freeradius/client/add_client"
CLIENT_SET_ENDPOINT = "/api/freeradius/client/set_client"
CLIENT_DEL_ENDPOINT = "/api/freeradius/client/del_client"
SERVICE_RECONFIGURE_ENDPOINT = "/api/freeradius/service/reconfigure"
SERVICE_STATUS_ENDPOINT = "/api/freeradius/service/status"


def _general(payload):
    if isinstance(payload, dict):
        return payload.get("general", payload.get("freeradius", {}).get("general", {}))
    return {}


def _desired_general(config, current_general):
    desired = {}
    for k, v in (current_general or {}).items():
        if isinstance(v, dict):
            for opt_k, opt_v in v.items():
                if isinstance(opt_v, dict) and str(opt_v.get("selected", "0")) in ("1", "true", "True"):
                    desired[k] = opt_k
                    break
        elif not isinstance(v, (list, dict)):
            desired[k] = str(v)
    desired["enabled"] = "1" if config.freeradius.enable_service else "0"
    desired["log_authbadpass"] = "1" if config.freeradius.log_authbadpass else "0"
    desired["log_authgoodpass"] = "1" if config.freeradius.log_authgoodpass else "0"
    if "vlanassign" in desired or config.freeradius.vlanassign:
        desired["vlanassign"] = "1" if config.freeradius.vlanassign else "0"
    return {"general": desired}


def _desired_client(config):
    return {
        "enabled": "1",
        "name": config.freeradius.client_name,
        "ip": config.freeradius.client_ip,
        "secret": config.freeradius.shared_secret,
        "require_ma": "0",
    }



def _current_client_ip(row):
    return str(row.get("ip") or row.get("ipaddr") or row.get("network") or row.get("networks") or "").strip()


def _uuid(row):
    return str(row.get("uuid") or row.get("__uuid") or "").strip() if isinstance(row, dict) else ""


def build_freeradius_base_plan(config, general_payload, client_payload, service_payload=None):
    conflicts = []
    warnings = []
    if not config.freeradius.enabled:
        return {"status": "SKIPPED", "changes": [], "conflicts": [], "warnings": [], "message": "FreeRADIUS automation disabled in config."}
    if not config.freeradius.shared_secret:
        conflicts.append({"type": "missing_shared_secret", "field": "[freeradius] shared_secret", "message": "Set OPNSENSE_RADIUS_SECRET or configure a secret before production writes."})
    current_general = _general(general_payload)
    if not isinstance(current_general, dict) or current_general == {}:
        conflicts.append({"type": "missing_general_schema", "endpoint": GENERAL_GET_ENDPOINT})
    desired_general_payload = _desired_general(config, current_general)
    changes = []
    for field in ("enabled", "log_authbadpass", "log_authgoodpass", "vlanassign"):
        if field in desired_general_payload["general"] and str(current_general.get(field, "")) != str(desired_general_payload["general"].get(field, "")):
            changes.append({"scope": "general", "field": field, "current": str(current_general.get(field, "")), "desired": str(desired_general_payload["general"].get(field, ""))})
    clients = client_identity_map(client_payload)
    desired_client = _desired_client(config)
    existing = clients.get(config.freeradius.client_name.lower())
    client_action = "CREATE"
    client_uuid = ""
    if existing:
        client_uuid = _uuid(existing)
        mismatches = []
        if _current_client_ip(existing) and _current_client_ip(existing) != config.freeradius.client_ip:
            mismatches.append({"field": "ip", "current": _current_client_ip(existing), "desired": config.freeradius.client_ip})
        client_action = "UPDATE" if mismatches else "NO_OP"
        if mismatches:
            changes.append({"scope": "client", "identity": config.freeradius.client_name, "decision": "UPDATE", "uuid": client_uuid, "mismatches": mismatches})
    else:
        changes.append({"scope": "client", "identity": config.freeradius.client_name, "decision": "CREATE"})
    status = "BLOCKED_SCHEMA_VERIFICATION" if conflicts else ("NO_OP" if not changes else "DRY_RUN_READY")
    return {
        "status": status,
        "current_state": {"general": current_general, "client_count": len(clients), "service": service_payload or {}},
        "desired_state": {"general_enabled": desired_general_payload["general"].get("enabled"), "client_name": config.freeradius.client_name, "client_ip": config.freeradius.client_ip, "auth_port": config.freeradius.auth_port, "acct_port": config.freeradius.acct_port},
        "changes": changes,
        "conflicts": conflicts,
        "warnings": warnings,
        "payloads": {"set_general": desired_general_payload, "client": {"client": desired_client}},
        "client_action": client_action,
        "client_uuid": client_uuid,
        "api_paths": {"general_get": GENERAL_GET_ENDPOINT, "general_set": GENERAL_SET_ENDPOINT, "client_search": CLIENT_SEARCH_ENDPOINT, "client_get": CLIENT_GET_ENDPOINT, "client_add": CLIENT_ADD_ENDPOINT, "client_set": CLIENT_SET_ENDPOINT + "/{uuid}", "client_delete": CLIENT_DEL_ENDPOINT + "/{uuid}", "reconfigure": SERVICE_RECONFIGURE_ENDPOINT},
        "rollback_plan": "restore captured general payload; delete only newly-created client by verified UUID/name; restore captured client payload for approved updates",
        "approval_gate": build_approval_gate(config, config.module_approvals.freeradius_base_approved, conflicts, "freeradius_base_approved"),
    }


def _find_client_uuid(api, identity):
    payload = api.get(CLIENT_SEARCH_ENDPOINT)
    row = client_identity_map(payload).get(identity.lower())
    return _uuid(row) if row else ""


def _apply_freeradius_base(config, api, plan, logger):
    before_general = api.get(GENERAL_GET_ENDPOINT)
    before_clients = api.get(CLIENT_SEARCH_ENDPOINT)
    created_client_uuid = ""
    try:
        if any(item.get("scope") == "general" for item in plan["changes"]):
            api.post(GENERAL_SET_ENDPOINT, plan["payloads"]["set_general"])
        if plan.get("client_action") == "CREATE":
            api.post(CLIENT_ADD_ENDPOINT, plan["payloads"]["client"])
            created_client_uuid = _find_client_uuid(api, config.freeradius.client_name)
        elif plan.get("client_action") == "UPDATE":
            client_uuid = plan.get("client_uuid")
            if not client_uuid:
                raise RuntimeError("Cannot update FreeRADIUS client without verified UUID")
            api.post(CLIENT_SET_ENDPOINT + "/" + client_uuid, plan["payloads"]["client"])
        reconfigure = api.post(SERVICE_RECONFIGURE_ENDPOINT, {})
        after_general = api.get(GENERAL_GET_ENDPOINT)
        after_clients = api.get(CLIENT_SEARCH_ENDPOINT)
        after_plan = build_freeradius_base_plan(config, after_general, after_clients)
        if after_plan["status"] != "NO_OP":
            raise RuntimeError("FreeRADIUS base semantic verification failed")
        return {"changed": True, "created_client_uuid": created_client_uuid, "after_plan": after_plan, "reconfigure": reconfigure}
    except Exception:
        logger.error("module_write_failed module=%s attempting_safe_rollback", MODULE_NAME)
        if created_client_uuid:
            try:
                api.post(CLIENT_DEL_ENDPOINT + "/" + created_client_uuid, {})
            except Exception as rollback_exc:
                logger.error("rollback_failed module=%s scope=client uuid=%s error=%s", MODULE_NAME, created_client_uuid, rollback_exc)
        try:
            api.post(GENERAL_SET_ENDPOINT, before_general)
            api.post(SERVICE_RECONFIGURE_ENDPOINT, {})
        except Exception as rollback_exc:
            logger.error("rollback_failed module=%s scope=general error=%s", MODULE_NAME, rollback_exc)
        raise


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "BLOCKED", False, "API is required for FreeRADIUS automation.")
    api = require_api(context)
    try:
        general_payload = api.get(GENERAL_GET_ENDPOINT)
        client_payload = api.get(CLIENT_SEARCH_ENDPOINT)
        try:
            service_payload = api.get(SERVICE_STATUS_ENDPOINT)
        except Exception:
            service_payload = {}
    except Exception as exc:
        if is_missing_plugin_error(exc):
            return ModuleResult(MODULE_NAME, "BLOCKED_DEPENDENCY", False, gateway_dependency_message(), {"verified_endpoints": [verified_endpoint_note(GENERAL_GET_ENDPOINT), verified_endpoint_note(CLIENT_SEARCH_ENDPOINT)], "error": str(exc)})
        raise
    plan = build_freeradius_base_plan(config, general_payload, client_payload, service_payload)
    if not plan["approval_gate"]["allowed"]:
        status = "DRY_RUN" if plan["status"] in ("DRY_RUN_READY", "NO_OP") else plan["status"]
        if plan["status"] == "NO_OP":
            status = "PASS"
        return ModuleResult(MODULE_NAME, status, False, "FreeRADIUS base plan generated; no writes performed.", {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(GENERAL_GET_ENDPOINT), verified_endpoint_note(CLIENT_SEARCH_ENDPOINT), verified_endpoint_note(SERVICE_STATUS_ENDPOINT)]})
    if plan["status"] == "NO_OP":
        return ModuleResult(MODULE_NAME, "PASS", False, "FreeRADIUS base already matches desired state.", {"plan": redact(plan)})
    result = _apply_freeradius_base(config, api, plan, logger)
    return ModuleResult(MODULE_NAME, "PASS", True, "FreeRADIUS base production write verified successfully.", {"result": redact(result)})


if __name__ == "__main__":
    print(run())
