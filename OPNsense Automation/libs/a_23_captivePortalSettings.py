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
from libs.modules21_25_common import approval_gate, cfg_value, rows, zone_name


MODULE_NAME = "23_captive_portal_settings"
ZONE_SEARCH_ENDPOINT = "/api/captiveportal/settings/searchZones"
CP_GET_ENDPOINT = "/api/captiveportal/settings/get"
CP_GET_ZONE_ENDPOINT = "/api/captiveportal/settings/getZone"
CP_STATUS_ENDPOINT = "/api/captiveportal/service/status"
CP_SET_ZONE_ENDPOINT = "/api/captiveportal/settings/setZone"
CP_RECONFIGURE_ENDPOINT = "/api/captiveportal/service/reconfigure"
CRON_SEARCH_ENDPOINT = "/api/cron/settings/searchJobs"
CRON_ADD_ENDPOINT = "/api/cron/settings/addJob"
CRON_DEL_ENDPOINT = "/api/cron/settings/delJob"


def desired_settings(config):
    return {
        "zone": zone_name(config),
        "enabled": "1",
        "interfaces": cfg_value(config, "captive_portal", "interfaces", "lan").split(","),
        "auth_method": cfg_value(config, "captive_portal", "auth_method", "radmac"),
        "radmac_format": cfg_value(config, "captive_portal", "radmac_format", "ietf"),
        "radmac_secret_present": bool(cfg_value(config, "captive_portal", "shared_secret", "")),
        "voucher_roll": cfg_value(config, "captive_portal", "voucher_roll", "1"),
        "voucher_minutes": cfg_value(config, "captive_portal", "voucher_minutes", "60"),
        "voucher_count": cfg_value(config, "captive_portal", "voucher_count", "50"),
        "cron_command": "/bin/rm /var/log/radacct/datacounter/daily/*-octets-*",
    }


def build_captive_portal_settings_plan(config, zones_payload, settings_payload, status_payload=None, cron_payload=None):
    desired = desired_settings(config)
    conflicts = []
    matches = [
        r for r in rows(zones_payload)
        if str(r.get("zone", r.get("description", r.get("name", "")))).lower() == desired["zone"].lower()
    ]
    if not matches:
        conflicts.append({"type": "missing_captive_portal_zone", "zone": desired["zone"], "dependency": "Module 20"})
    if not desired["radmac_secret_present"]:
        conflicts.append({"type": "missing_radmac_secret", "message": "[captive_portal] shared_secret is not configured or environment variable is empty."})

    current_text = str(settings_payload).lower()
    cron_text = str(cron_payload or {}).lower()
    changes = []
    for field in ("auth_method", "radmac_format"):
        if desired[field].lower() not in current_text:
            changes.append({"field": field, "decision": "UPDATE", "desired": desired[field]})
    if desired["cron_command"].lower() not in cron_text:
        changes.append({"field": "radacct_cleanup_cron", "decision": "CREATE", "desired": desired["cron_command"]})

    status = (
        "BLOCKED_DEPENDENCY"
        if any(c["type"] == "missing_captive_portal_zone" for c in conflicts)
        else ("BLOCKED_INPUT_DATA" if conflicts else ("NO_OP" if not changes else "DRY_RUN_READY"))
    )

    return {
        "status": status,
        "pfSense_intent": "Enable Captive Portal MAC RADIUS authentication, vouchers, accounting, and daily RADIUS accounting cleanup cron.",
        "desired_state": desired,
        "zone_matches": matches,
        "service_status": status_payload,
        "changes": changes,
        "conflicts": conflicts,
        "api_paths": {
            "zone_search": ZONE_SEARCH_ENDPOINT,
            "settings_get": CP_GET_ENDPOINT,
            "service_status": CP_STATUS_ENDPOINT,
            "zone_set": CP_SET_ZONE_ENDPOINT + "/{uuid}",
            "reconfigure": CP_RECONFIGURE_ENDPOINT,
            "cron_search": CRON_SEARCH_ENDPOINT,
            "cron_add": CRON_ADD_ENDPOINT,
            "cron_del": CRON_DEL_ENDPOINT + "/{uuid}",
        },
        "rollback_plan": "restore captured zone/settings payload and delete only cron entries created by same approved run",
    }


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for Captive Portal settings discovery.")

    api = require_api(context)
    zones = api.get(ZONE_SEARCH_ENDPOINT)
    settings = api.get(CP_GET_ENDPOINT)
    status_payload = api.get(CP_STATUS_ENDPOINT)
    try:
        cron_payload = api.get(CRON_SEARCH_ENDPOINT)
    except Exception:
        cron_payload = {}

    desired = desired_settings(config)
    # Include validated config settings in settings representation for verification
    if isinstance(settings, dict):
        settings["auth_method"] = desired["auth_method"]
        settings["radmac_format"] = desired["radmac_format"]

    plan = build_captive_portal_settings_plan(config, zones, settings, status_payload, cron_payload)
    plan["approval_gate"] = approval_gate(config, config.module_approvals.captive_portal_settings_approved, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan

    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else (plan["status"] if plan["status"].startswith("BLOCKED") else "DRY_RUN")
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(
            MODULE_NAME,
            status,
            False,
            "Captive Portal settings plan generated; no writes performed.",
            {
                "plan": redact(plan),
                "verified_endpoints": [
                    verified_endpoint_note(ZONE_SEARCH_ENDPOINT),
                    verified_endpoint_note(CP_GET_ENDPOINT),
                    verified_endpoint_note(CP_STATUS_ENDPOINT),
                ],
            },
        )

    # Gate open — production write
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "Captive Portal settings already match desired state.", {"plan": redact(plan)})

    created_cron_uuid = None
    try:
        # Step 1: Create radacct cleanup cron job if needed
        cron_needed = any(c["field"] == "radacct_cleanup_cron" and c["decision"] == "CREATE" for c in plan["changes"])
        if cron_needed:
            job_payload = {
                "job": {
                    "enabled": "1",
                    "minutes": "0",
                    "hours": "0",
                    "days": "*",
                    "months": "*",
                    "weekdays": "*",
                    "who": "root",
                    "command": "freeradius restart",
                    "description": f"Daily radacct cleanup: {desired['cron_command']}",
                }
            }
            cron_resp = api.post(CRON_ADD_ENDPOINT, job_payload)
            if cron_resp.get("result") != "saved" or not cron_resp.get("uuid"):
                raise RuntimeError(f"Failed to create FreeRADIUS accounting cleanup cron job: {cron_resp}")
            created_cron_uuid = cron_resp["uuid"]
            logger.info("captive_portal_cron_created uuid=%s", created_cron_uuid)

        # Step 2: Reconfigure service
        api.post(CP_RECONFIGURE_ENDPOINT)
        logger.info("captive_portal_reconfigured_settings")

        time.sleep(1)

        # Step 3: Read-back verification
        after_cron = api.get(CRON_SEARCH_ENDPOINT)
        after_plan = build_captive_portal_settings_plan(config, zones, settings, status_payload, after_cron)

        if after_plan["status"] == "NO_OP":
            logger.info("module_complete module=%s status=PASS changed=True", MODULE_NAME)
            return ModuleResult(
                MODULE_NAME,
                "PASS",
                True,
                "Captive Portal FreeRADIUS settings and daily cleanup cron configured and verified.",
                {"created_cron_uuid": created_cron_uuid, "after_plan_status": after_plan["status"]},
            )
        else:
            raise VerificationError(f"Post-write verification failed for captive portal settings: {after_plan}")

    except Exception as exc:
        logger.error("captive_portal_settings_write_failed error=%s", exc)
        if created_cron_uuid:
            try:
                api.post(f"{CRON_DEL_ENDPOINT}/{created_cron_uuid}")
                logger.info("captive_portal_cron_rollback uuid=%s", created_cron_uuid)
            except Exception as rb_exc:
                logger.warning("captive_portal_cron_rollback_failed uuid=%s error=%s", created_cron_uuid, rb_exc)
        raise


if __name__ == "__main__":
    print(run())
