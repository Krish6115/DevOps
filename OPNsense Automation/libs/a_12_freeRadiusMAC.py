from libs.a_00_includes_config import load_config
from libs.a_00_includes_datafetcher import DataFetcher, DataFetcherError
from libs.a_00_includes_functions import ModuleResult, build_context, redact, require_api, verified_endpoint_note
from libs.freeradius_common import build_approval_gate, build_user_payload, compare_existing_user, gateway_dependency_message, is_missing_plugin_error, parse_radius_macs, user_identity_map, validate_mac, validate_user_item

MODULE_NAME = "12_freeradius_macs"
USER_SEARCH_ENDPOINT = "/api/freeradius/user/search_user?rowCount=-1"
USER_GET_ENDPOINT = "/api/freeradius/user/get_user"

USER_ADD_ENDPOINT = "/api/freeradius/user/add_user"
USER_SET_ENDPOINT = "/api/freeradius/user/set_user"
USER_DEL_ENDPOINT = "/api/freeradius/user/del_user"
SERVICE_RECONFIGURE_ENDPOINT = "/api/freeradius/service/reconfigure"


def _unsupported_limits(item):
    return [field for field in ("sessiontimeout", "amountoftime", "traffic", "bandwidth_up", "bandwidth_down") if item.get(field)]


def build_freeradius_mac_plan(config, user_payload, workbook_rows):
    conflicts = []
    warnings = []
    desired = parse_radius_macs(workbook_rows, config.freeradius.mac_password_source, config.freeradius.shared_secret)
    current = user_identity_map(user_payload)
    seen = {}
    diff = []
    for item in desired:
        if not validate_mac(item["mac"]):
            conflicts.append({"type": "invalid_mac", "sno": item["sno"], "mac": item["mac"]})
        validate_user_item(item, conflicts)
        if item["username"] in seen:
            conflicts.append({"type": "duplicate_desired_mac", "mac": item["username"], "rows": [seen[item["username"]], item["sno"]]})
        seen[item["username"]] = item["sno"]
        unsupported = _unsupported_limits(item)
        if unsupported:
            warnings.append({"type": "unsupported_legacy_mac_limit_fields", "mac": item["mac"], "fields": unsupported, "message": "These legacy pfSense fields are not mapped until OPNsense FreeRADIUS schema is production-verified."})
        existing = current.get(item["username"].lower())
        payload = build_user_payload(item, config.freeradius.password_encryption)
        if not existing:
            diff.append({"identity": item["username"], "decision": "CREATE", "payload": payload})
        else:
            mismatches = compare_existing_user(existing, item)
            if mismatches:
                conflicts.append({"type": "freeradius_mac_collision", "identity": item["username"], "mismatches": mismatches, "message": "MAC identity exists with different visible fields; no blind overwrite."})
                diff.append({"identity": item["username"], "decision": "CONFLICT", "uuid": existing.get("uuid"), "mismatches": mismatches})
            else:
                diff.append({"identity": item["username"], "decision": "NO_OP", "uuid": existing.get("uuid"), "secret_verified": False})
    status = "BLOCKED_SCHEMA_VERIFICATION" if conflicts else ("NO_OP" if all(row["decision"] == "NO_OP" for row in diff) else "DRY_RUN_READY")
    return {"status": status, "desired_count": len(desired), "current_count": len(current), "diff": diff, "conflicts": conflicts, "warnings": warnings, "api_paths": {"search": USER_SEARCH_ENDPOINT, "get_template": USER_GET_ENDPOINT, "add": USER_ADD_ENDPOINT, "set": USER_SET_ENDPOINT + "/{uuid}", "reconfigure": SERVICE_RECONFIGURE_ENDPOINT}, "rollback_plan": "delete newly-created FreeRADIUS MAC user records only by verified UUID/username; restore captured row for approved updates", "approval_gate": build_approval_gate(config, config.module_approvals.freeradius_macs_approved, conflicts, "freeradius_macs_approved")}


def _row_uuid(row):
    return str(row.get("uuid") or row.get("__uuid") or "").strip() if isinstance(row, dict) else ""


def _find_user_uuid(api, identity):
    payload = api.get(USER_SEARCH_ENDPOINT)
    row = user_identity_map(payload).get(identity.lower())
    return _row_uuid(row) if row else ""


def _apply_user_creates(config, api, plan, logger):
    created = []
    try:
        for item in plan["diff"]:
            if item.get("decision") != "CREATE":
                continue
            api.post(USER_ADD_ENDPOINT, item["payload"])
            uuid = _find_user_uuid(api, item["identity"])
            created.append({"identity": item["identity"], "uuid": uuid})
        reconfigure = api.post(SERVICE_RECONFIGURE_ENDPOINT, {})
        after = api.get(USER_SEARCH_ENDPOINT)
        # Use the original desired identities from the plan for semantic verification.
        synthetic_rows = []
        for item in plan["diff"]:
            payload_user = item.get("payload", {}).get("user", {})
            if payload_user:
                synthetic_rows.append(["1", payload_user.get("username", ""), payload_user.get("description", ""), "", "", "", "", "", ""])
        after_plan = build_freeradius_mac_plan(config, after, synthetic_rows)
        if after_plan["status"] != "NO_OP":
            raise RuntimeError("12_freeradius_macs semantic verification failed")
        return {"changed": bool(created), "created": created, "after_plan": after_plan, "reconfigure": reconfigure}
    except Exception:
        logger.error("module_write_failed module=%s attempting_safe_rollback", MODULE_NAME)
        for item in created:
            if item.get("uuid"):
                try:
                    api.post(USER_DEL_ENDPOINT + "/" + item["uuid"], {})
                except Exception as rollback_exc:
                    logger.error("rollback_failed module=%s identity=%s uuid=%s error=%s", MODULE_NAME, item.get("identity"), item.get("uuid"), rollback_exc)
        raise


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "BLOCKED", False, "API is required for FreeRADIUS MAC automation.")
    try:
        rows = DataFetcher().fetch("freeradius_MACs")
    except DataFetcherError as exc:
        return ModuleResult(MODULE_NAME, "BLOCKED_INPUT_DATA", False, "Unable to read freeradius_MACs: " + str(exc))
    api = require_api(context)
    try:
        user_payload = api.get(USER_SEARCH_ENDPOINT)
    except Exception as exc:
        if is_missing_plugin_error(exc):
            return ModuleResult(MODULE_NAME, "BLOCKED_DEPENDENCY", False, gateway_dependency_message(), {"desired_count": len(rows), "verified_endpoints": [verified_endpoint_note(USER_SEARCH_ENDPOINT)], "error": str(exc)})
        raise
    plan = build_freeradius_mac_plan(config, user_payload, rows)
    if not plan["approval_gate"]["allowed"]:
        status = "DRY_RUN" if plan["status"] in ("DRY_RUN_READY", "NO_OP") else plan["status"]
        if plan["status"] == "NO_OP":
            status = "PASS"
        return ModuleResult(MODULE_NAME, status, False, "FreeRADIUS MAC plan generated; no writes performed.", {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(USER_SEARCH_ENDPOINT), verified_endpoint_note(USER_GET_ENDPOINT)]})
    if plan["status"] == "NO_OP":
        return ModuleResult(MODULE_NAME, "PASS", False, "FreeRADIUS MAC entries already match desired state.", {"plan": redact(plan)})
    result = _apply_user_creates(config, api, plan, logger)
    return ModuleResult(MODULE_NAME, "PASS", result["changed"], "FreeRADIUS MAC production write verified successfully.", {"result": redact(result)})


if __name__ == "__main__":
    print(run())
