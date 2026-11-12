import time
from typing import Any, Dict, List, Optional

from libs.a_00_includes_config import load_config
from libs.a_00_includes_datafetcher import DataFetcher
from libs.a_00_includes_functions import (
    ModuleResult,
    build_context,
    redact,
    require_api,
    verified_endpoint_note,
)

MODULE_NAME = "16_wol"
WOL_SEARCH_ENDPOINT = "/api/wol/wol/searchHost"
WOL_GET_ENDPOINT = "/api/wol/wol/getHost"
WOL_ADD_ENDPOINT = "/api/wol/wol/addHost"
WOL_SET_ENDPOINT = "/api/wol/wol/setHost"
WOL_DEL_ENDPOINT = "/api/wol/wol/delHost"
WOL_SEARCH_ENDPOINTS = [WOL_SEARCH_ENDPOINT, "/api/wol/wol/search_host"]


def _desired_wol_entries(fetcher=None):
    fetcher = fetcher or DataFetcher()
    entries = []
    seen = set()
    for row in fetcher.fetch("WOLs"):
        sno = row[0].strip() if len(row) > 0 else ""
        interface = row[1].strip() if len(row) > 1 else ""
        mac = row[2].strip().lower() if len(row) > 2 else ""
        descr = row[3].strip() if len(row) > 3 else ""
        if not sno or not mac:
            continue
        if mac in seen:
            continue
        seen.add(mac)
        entries.append({
            "sno": sno,
            "interface": interface.lower() if interface else "lan",
            "mac": mac,
            "description": descr,
        })
    return entries


def _current_wol_entries(payload):
    current = {}
    if not isinstance(payload, dict):
        return current
    rows = payload.get("rows", [])
    if isinstance(rows, list):
        for row in rows:
            mac = str(row.get("mac", "")).strip().lower()
            if mac:
                current[mac] = row
    return current


def _payload_for(item):
    return {
        "host": {
            "interface": item.get("interface", "lan").lower(),
            "mac": item["mac"],
            "descr": item.get("description", ""),
        }
    }


def build_wol_plan(config, current_payload=None, fetcher=None, endpoint_status="UNAVAILABLE"):
    desired = _desired_wol_entries(fetcher)
    current = _current_wol_entries(current_payload)
    current_text = str(current_payload or {}).lower()

    diff = []
    for item in desired:
        existing = current.get(item["mac"]) or (item["mac"].lower() in current_text)
        if existing:
            existing_row = current.get(item["mac"], {})
            diff.append({
                "mac": item["mac"],
                "interface": item["interface"],
                "description": item["description"],
                "decision": "NO_OP",
                "uuid": existing_row.get("uuid", ""),
            })
        else:
            diff.append({
                "mac": item["mac"],
                "interface": item["interface"],
                "description": item["description"],
                "decision": "CREATE",
                "payload": _payload_for(item),
            })

    conflicts = []
    if endpoint_status == "UNAVAILABLE":
        conflicts.append({"type": "missing_wol_api", "message": "No OPNsense Wake-on-LAN API endpoint is available on this firewall."})

    decisions = [d["decision"] for d in diff]
    if conflicts:
        status = "BLOCKED_DEPENDENCY"
    elif not diff or all(d == "NO_OP" for d in decisions):
        status = "NO_OP"
    else:
        status = "DRY_RUN_READY"

    return {
        "status": status,
        "pfSense_intent": "Create reusable Wake-on-LAN host entries from workbook MAC/interface rows.",
        "desired_entries": desired,
        "diff": diff,
        "conflicts": conflicts,
        "api_paths": {
            "search": WOL_SEARCH_ENDPOINT,
            "get": WOL_GET_ENDPOINT,
            "add": WOL_ADD_ENDPOINT,
            "set": WOL_SET_ENDPOINT + "/{uuid}",
            "delete": WOL_DEL_ENDPOINT + "/{uuid}",
        },
        "rollback_plan": "delete newly created WOL entries by UUID",
    }


def _approval_gate(config, conflicts):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not config.module_approvals.wol_approved:
        reasons.append("wol_approved is false")
    if conflicts:
        reasons.append("plan has conflicts")
    return {"allowed": not reasons, "reasons": reasons}


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for WOL discovery.")
    api = require_api(context)

    payload = None
    for endpoint in WOL_SEARCH_ENDPOINTS:
        try:
            payload = api.get(endpoint)
            break
        except Exception as exc:
            logger.info("wol_endpoint_unavailable endpoint=%s error=%s", endpoint, exc)

    if payload is None:
        plan = build_wol_plan(config)
        return ModuleResult(MODULE_NAME, "BLOCKED_DEPENDENCY", False, "Wake-on-LAN API is unavailable.", {"plan": redact(plan)})

    plan = build_wol_plan(config, payload, endpoint_status="LIVE_VERIFIED")
    plan["approval_gate"] = _approval_gate(config, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan

    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else "DRY_RUN"
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(MODULE_NAME, status, False, "WOL plan generated; no writes performed.", {
            "plan": redact(plan),
            "verified_endpoint": WOL_SEARCH_ENDPOINT,
        })

    # Gate open — production write
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "WOL entries already match desired state.", {"plan": redact(plan)})

    created = []
    try:
        for item in plan["diff"]:
            if item["decision"] == "CREATE":
                resp = api.post(WOL_ADD_ENDPOINT, item["payload"])
                if resp.get("result") != "saved":
                    raise RuntimeError(f"Failed to create WOL entry for {item['mac']}: {resp}")
                uuid = resp.get("uuid", "")
                created.append({"mac": item["mac"], "description": item["description"], "uuid": uuid})
                logger.info("wol_entry_created mac=%s descr=%s uuid=%s", item["mac"], item["description"], uuid)

        time.sleep(1)
        # Read-back verification
        after_payload = api.get(WOL_SEARCH_ENDPOINT)
        after_plan = build_wol_plan(config, after_payload, endpoint_status="LIVE_VERIFIED")

        changed = bool(created)
        if after_plan["status"] == "NO_OP" or all(i["decision"] == "NO_OP" for i in after_plan["diff"]):
            logger.info("module_complete module=%s status=PASS changed=%s created=%s", MODULE_NAME, changed, len(created))
            return ModuleResult(
                MODULE_NAME,
                "PASS",
                changed,
                f"Wake-on-LAN configuration written and verified. Created: {len(created)} entries.",
                {"created_count": len(created), "after_plan_status": after_plan["status"]},
            )
        logger.error("module_verify_failed module=%s after_plan=%s", MODULE_NAME, redact(after_plan))
        return ModuleResult(MODULE_NAME, "FAIL", changed, "WOL write completed but read-back verification failed.", {"created": len(created), "after_plan": redact(after_plan)})

    except Exception as exc:
        logger.error("module_write_failed module=%s error=%s", MODULE_NAME, exc)
        rollback = []
        for entry in created:
            uuid = entry.get("uuid")
            if uuid:
                try:
                    api.post(f"{WOL_DEL_ENDPOINT}/{uuid}", {})
                    rollback.append({"mac": entry["mac"], "uuid": uuid, "status": "deleted"})
                except Exception as rb_exc:
                    rollback.append({"mac": entry["mac"], "uuid": uuid, "status": "failed", "error": str(rb_exc)})
        return ModuleResult(MODULE_NAME, "FAIL", bool(created), f"WOL write failed: {exc}", {"rollback": rollback, "created": len(created)})


if __name__ == "__main__":
    print(run())

