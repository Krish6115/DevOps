import configparser
import time
from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import (
    ModuleResult,
    build_context,
    require_api,
    verified_endpoint_note,
    redact,
    VerificationError,
)


MODULE_NAME = "20_captive_portal_zone"
CP_SEARCH_ZONES_ENDPOINT = "/api/captiveportal/settings/searchZones"
CP_GET_ENDPOINT = "/api/captiveportal/settings/get"
CP_ADD_ZONE_ENDPOINT = "/api/captiveportal/settings/addZone"
CP_SET_ZONE_ENDPOINT = "/api/captiveportal/settings/setZone"
CP_DEL_ZONE_ENDPOINT = "/api/captiveportal/settings/delZone"
CP_RECONFIGURE_ENDPOINT = "/api/captiveportal/service/reconfigure"
DEFAULT_ZONE_NAME = "CaptivePortal"


def _desired_zone(config):
    name = getattr(config, "captive_portal_zone_name", "")
    if not name and hasattr(config, "path") and config.path.exists():
        parser = configparser.ConfigParser()
        parser.read(str(config.path), encoding="utf-8-sig")
        if parser.has_option("captive_portal", "zone_name"):
            name = parser.get("captive_portal", "zone_name").strip()
    if not name:
        name = DEFAULT_ZONE_NAME
    return {"zone": name, "description": name, "enabled": "1"}


def _rows(payload):
    return payload.get("rows", []) if isinstance(payload, dict) else []


def build_captive_portal_zone_plan(config, zones_payload, settings_payload=None):
    desired = _desired_zone(config)
    matches = [
        row for row in _rows(zones_payload)
        if str(row.get("zone", row.get("description", row.get("name", "")))).lower() == desired["zone"].lower()
    ]
    conflicts = []
    if len(matches) > 1:
        conflicts.append({"type": "duplicate_zone_identity", "zone": desired["zone"], "count": len(matches)})
    decision = "CONFLICT" if conflicts else ("NO_OP" if matches else "CREATE")
    status = "BLOCKED_SCHEMA" if conflicts else ("NO_OP" if decision == "NO_OP" else "DRY_RUN_READY")
    return {
        "status": status,
        "pfSense_intent": "Create the Captive Portal zone used by later allowed MAC/IP/settings modules.",
        "desired_zone": desired,
        "current_matches": matches,
        "diff": [{"zone": desired["zone"], "decision": decision, "runtime_uuid": matches[0].get("uuid") if matches else None}],
        "conflicts": conflicts,
        "api_paths": {
            "search_zones": CP_SEARCH_ZONES_ENDPOINT,
            "get": CP_GET_ENDPOINT,
            "add_zone": CP_ADD_ZONE_ENDPOINT,
            "set_zone": CP_SET_ZONE_ENDPOINT + "/{uuid}",
            "del_zone": CP_DEL_ZONE_ENDPOINT + "/{uuid}",
            "reconfigure": CP_RECONFIGURE_ENDPOINT,
        },
        "rollback_plan": "delete only the zone created by the same approved run after UUID/name verification; never delete pre-existing zones",
    }


def _approval_gate(config, conflicts):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not config.module_approvals.captive_portal_zone_approved:
        reasons.append("captive_portal_zone_approved is false")
    if conflicts:
        reasons.append("plan has conflicts")
    return {"allowed": not reasons, "reasons": reasons}


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for Captive Portal zone discovery.")

    api = require_api(context)
    try:
        zones_payload = api.get(CP_SEARCH_ZONES_ENDPOINT)
        settings_payload = api.get(CP_GET_ENDPOINT)
    except Exception as exc:
        return ModuleResult(MODULE_NAME, "BLOCKED_SCHEMA", False, "Captive Portal API endpoint is unavailable.", {"error": str(exc)})

    plan = build_captive_portal_zone_plan(config, zones_payload, settings_payload)
    plan["approval_gate"] = _approval_gate(config, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan

    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else ("BLOCKED_SCHEMA" if plan["conflicts"] else "DRY_RUN")
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(
            MODULE_NAME,
            status,
            False,
            "Captive Portal zone plan generated; no writes performed.",
            {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(CP_SEARCH_ZONES_ENDPOINT), verified_endpoint_note(CP_GET_ENDPOINT)]},
        )

    # Gate open — production write
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "Captive Portal zone already matches desired state.", {"plan": redact(plan)})

    created_uuid = None
    desired_zone_name = plan["desired_zone"]["zone"]
    try:
        payload = {
            "zone": {
                "enabled": "1",
                "interfaces": "lan",
                "description": desired_zone_name,
            }
        }
        resp = api.post(CP_ADD_ZONE_ENDPOINT, payload)
        if resp.get("result") != "saved" or not resp.get("uuid"):
            raise RuntimeError(f"Failed to create Captive Portal zone {desired_zone_name}: {resp}")
        created_uuid = resp["uuid"]
        logger.info("captive_portal_zone_created zone=%s uuid=%s", desired_zone_name, created_uuid)

        api.post(CP_RECONFIGURE_ENDPOINT)
        logger.info("captive_portal_reconfigured")

        time.sleep(1)

        # Read-back verification
        after_zones = api.get(CP_SEARCH_ZONES_ENDPOINT)
        after_plan = build_captive_portal_zone_plan(config, after_zones)

        if after_plan["status"] == "NO_OP":
            logger.info("module_complete module=%s status=PASS changed=True created_uuid=%s", MODULE_NAME, created_uuid)
            return ModuleResult(
                MODULE_NAME,
                "PASS",
                True,
                f"Captive Portal zone '{desired_zone_name}' created and verified.",
                {"created_uuid": created_uuid, "after_plan_status": after_plan["status"]},
            )
        else:
            raise VerificationError(f"Post-write verification failed for zone '{desired_zone_name}': {after_plan}")

    except Exception as exc:
        logger.error("captive_portal_zone_write_failed error=%s", exc)
        if created_uuid:
            try:
                api.post(f"{CP_DEL_ZONE_ENDPOINT}/{created_uuid}")
                api.post(CP_RECONFIGURE_ENDPOINT)
                logger.info("captive_portal_zone_rollback uuid=%s", created_uuid)
            except Exception as rb_exc:
                logger.warning("captive_portal_zone_rollback_failed uuid=%s error=%s", created_uuid, rb_exc)
        raise


if __name__ == "__main__":
    print(run())
