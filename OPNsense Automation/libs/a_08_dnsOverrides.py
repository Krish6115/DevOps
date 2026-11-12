import ipaddress

from libs.a_00_includes_config import load_config
from libs.a_00_includes_datafetcher import DataFetcher
from libs.a_00_includes_functions import ModuleResult, build_context, redact, require_api, verified_endpoint_note

MODULE_NAME = "08_dns_overrides"
UNBOUND_SEARCH_HOST_ENDPOINT = "/api/unbound/settings/searchHostOverride"
UNBOUND_GET_HOST_ENDPOINT = "/api/unbound/settings/getHostOverride"
UNBOUND_ADD_HOST_ENDPOINT = "/api/unbound/settings/addHostOverride"
UNBOUND_SET_HOST_ENDPOINT = "/api/unbound/settings/setHostOverride"
UNBOUND_DEL_HOST_ENDPOINT = "/api/unbound/settings/delHostOverride"
UNBOUND_RECONFIGURE_ENDPOINT = "/api/unbound/service/reconfigure"


def _desired_from_rows(rows):
    desired = []
    for row in rows:
        sno = row[0] if len(row) > 0 else ""
        fqdn = row[1] if len(row) > 1 else ""
        server = row[2] if len(row) > 2 else ""
        description = row[3] if len(row) > 3 else ""
        if not sno:
            continue
        if "." not in fqdn:
            desired.append({"sno": sno, "error": "FQDN must contain hostname and domain", "fqdn": fqdn})
            continue
        hostname, domain = fqdn.split(".", 1)
        desired.append({"sno": sno, "hostname": hostname.strip(), "domain": domain.strip(), "server": server.strip(), "description": description.strip(), "identity": (hostname.strip().lower(), domain.strip().lower())})
    return desired


def _current_by_identity(payload):
    current = {}
    for row in payload.get("rows", []) if isinstance(payload, dict) else []:
        host = str(row.get("hostname", row.get("host", ""))).strip().lower()
        domain = str(row.get("domain", "")).strip().lower()
        if host and domain:
            current[(host, domain)] = row
    return current


def _validate_desired(desired):
    conflicts = []
    seen = {}
    for item in desired:
        if item.get("error"):
            conflicts.append({"type": "invalid_fqdn", "row": item})
            continue
        identity = item["identity"]
        if identity in seen:
            conflicts.append({"type": "duplicate_desired_override", "identity": ".".join(identity), "rows": [seen[identity], item["sno"]]})
        seen[identity] = item["sno"]
        try:
            ipaddress.ip_address(item["server"])
        except ValueError:
            conflicts.append({"type": "invalid_override_ip", "identity": ".".join(identity), "server": item["server"]})
    return conflicts


def _payload_for(item):
    return {"host": {"enabled": "1", "hostname": item["hostname"], "domain": item["domain"], "server": item["server"], "description": item.get("description", ""), "rr": "A", "mx": "", "mxprio": "", "ttl": "", "aliases": "", "addptr": "1"}}


def build_dns_overrides_plan(config, current_payload, workbook_rows, allow_updates=False):
    desired = _desired_from_rows(workbook_rows)
    conflicts = _validate_desired(desired)
    current = _current_by_identity(current_payload)
    diff = []
    for item in desired:
        if item.get("error"):
            continue
        row = current.get(item["identity"])
        if row is None:
            diff.append({"identity": ".".join(item["identity"]), "decision": "CREATE", "payload": _payload_for(item)})
            continue
        current_server = str(row.get("server", "")).strip()
        if current_server == item["server"]:
            diff.append({"identity": ".".join(item["identity"]), "decision": "NO_OP", "uuid": row.get("uuid"), "current_server": current_server})
        elif row.get("uuid") and allow_updates:
            diff.append({"identity": ".".join(item["identity"]), "decision": "UPDATE", "uuid": row["uuid"], "current_server": current_server, "desired_server": item["server"], "payload": _payload_for(item)})
        else:
            conflicts.append({"type": "host_override_collision", "identity": ".".join(item["identity"]), "current_server": current_server, "desired_server": item["server"], "message": "Identity hostname+domain exists with different target; no blind overwrite."})
            diff.append({"identity": ".".join(item["identity"]), "decision": "CONFLICT", "uuid": row.get("uuid"), "current_server": current_server, "desired_server": item["server"]})
    decisions = [r["decision"] for r in diff]
    if conflicts:
        status = "BLOCKED_SCHEMA_VERIFICATION"
    elif all(d == "NO_OP" for d in decisions):
        status = "NO_OP"
    else:
        status = "DRY_RUN_READY"
    return {"status": status, "desired_count": len([x for x in desired if not x.get("error")]), "current_count": len(current), "diff": diff, "conflicts": conflicts, "api_paths": {"search": UNBOUND_SEARCH_HOST_ENDPOINT, "get_template": UNBOUND_GET_HOST_ENDPOINT, "add": UNBOUND_ADD_HOST_ENDPOINT, "set": UNBOUND_SET_HOST_ENDPOINT + "/{uuid}", "delete": UNBOUND_DEL_HOST_ENDPOINT + "/{uuid}", "reconfigure": UNBOUND_RECONFIGURE_ENDPOINT}, "rollback_plan": "delete only newly-created host overrides by verified UUID/identity; restore captured pre-update payload for updates"}


def _production_approval_gate(config, conflicts):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not config.module_approvals.dns_overrides_approved:
        reasons.append("dns_overrides_approved is false")
    if conflicts:
        reasons.append("plan has conflicts")
    return {"allowed": (not config.dry_run) and (not config.api.read_only) and config.module_approvals.dns_overrides_approved and not conflicts, "reasons": reasons}


def _uuid_for_identity(host_payload, identity):
    current = _current_by_identity(host_payload)
    row = current.get(identity)
    return row.get("uuid") if row else None


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for DNS override discovery.")
    api = require_api(context)
    rows = DataFetcher().fetch("dns_overrides")
    host_payload = api.get(UNBOUND_SEARCH_HOST_ENDPOINT)
    api.get(UNBOUND_GET_HOST_ENDPOINT)
    plan = build_dns_overrides_plan(config, host_payload, rows, allow_updates=config.module_approvals.dns_overrides_approved)
    plan["approval_gate"] = _production_approval_gate(config, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan
    if not plan["approval_gate"]["allowed"]:
        if plan["status"] == "NO_OP":
            status = "PASS"
        elif plan["conflicts"]:
            status = "BLOCKED_SCHEMA_VERIFICATION"
        else:
            status = "DRY_RUN"
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(MODULE_NAME, status, False, "DNS override plan generated; no writes performed.", {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(UNBOUND_SEARCH_HOST_ENDPOINT), verified_endpoint_note(UNBOUND_GET_HOST_ENDPOINT)]})
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "DNS overrides already match desired state.", {"plan": redact(plan)})
    created = []
    updated = []
    before = host_payload
    try:
        for item in plan["diff"]:
            if item["decision"] == "CREATE":
                api.post(UNBOUND_ADD_HOST_ENDPOINT, item["payload"])
                created.append(item["identity"])
                logger.info("dns_override_created identity=%s", item["identity"])
            elif item["decision"] == "UPDATE":
                api.post(UNBOUND_SET_HOST_ENDPOINT + "/" + item["uuid"], item["payload"])
                updated.append({"identity": item["identity"], "uuid": item["uuid"], "old": item["current_server"], "new": item["desired_server"]})
                logger.info("dns_override_updated identity=%s uuid=%s", item["identity"], item["uuid"])
        reconfigure = api.post(UNBOUND_RECONFIGURE_ENDPOINT, {})
        after = api.get(UNBOUND_SEARCH_HOST_ENDPOINT)
        after_plan = build_dns_overrides_plan(config, after, rows)
        changed = bool(created or updated)
        if after_plan["status"] == "NO_OP" or all(i["decision"] == "NO_OP" for i in after_plan["diff"]):
            logger.info("module_complete module=%s status=PASS changed=%s created=%s updated=%s", MODULE_NAME, changed, len(created), len(updated))
            return ModuleResult(MODULE_NAME, "PASS", changed, "DNS override production write verified. Created: " + str(len(created)) + ", Updated: " + str(len(updated)) + ".", {"created": created, "updated": updated, "after_plan": redact(after_plan), "reconfigure": reconfigure})
        logger.error("module_verify_failed module=%s after_plan=%s", MODULE_NAME, redact(after_plan))
        return ModuleResult(MODULE_NAME, "FAIL", changed, "DNS override write completed but read-back did not reach NO_OP.", {"created": created, "updated": updated, "before": redact(before), "after_plan": redact(after_plan), "reconfigure": reconfigure})
    except Exception as exc:
        logger.error("module_write_failed module=%s error=%s", MODULE_NAME, exc)
        rollback = []
        try:
            current_after_failure = api.get(UNBOUND_SEARCH_HOST_ENDPOINT)
            for identity_text in created:
                identity = tuple(identity_text.split(".", 1))
                uuid = _uuid_for_identity(current_after_failure, identity)
                if uuid:
                    try:
                        api.post(UNBOUND_DEL_HOST_ENDPOINT + "/" + uuid, {})
                        rollback.append({"identity": identity_text, "uuid": uuid, "status": "deleted"})
                    except Exception as rb_exc:
                        rollback.append({"identity": identity_text, "uuid": uuid, "status": "rollback_failed", "error": str(rb_exc)})
        except Exception:
            pass
        return ModuleResult(MODULE_NAME, "FAIL", bool(created or updated), "DNS override write failed: " + str(exc), {"rollback": rollback})


if __name__ == "__main__":
    print(run())
