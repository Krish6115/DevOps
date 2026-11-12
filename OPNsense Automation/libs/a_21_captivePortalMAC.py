import time
from libs.a_00_includes_config import load_config
from libs.a_00_includes_datafetcher import DataFetcher
from libs.a_00_includes_functions import (
    ModuleResult,
    build_context,
    require_api,
    verified_endpoint_note,
    redact,
    VerificationError,
)
from libs.modules21_25_common import approval_gate, normalize_mac, rows, zone_name


MODULE_NAME = "21_captive_portal_macs"
ZONE_SEARCH_ENDPOINT = "/api/captiveportal/settings/searchZones"
CP_GET_ENDPOINT = "/api/captiveportal/settings/get"
CP_GET_ZONE_ENDPOINT = "/api/captiveportal/settings/getZone"
CP_SET_ZONE_ENDPOINT = "/api/captiveportal/settings/setZone"
CP_RECONFIGURE_ENDPOINT = "/api/captiveportal/service/reconfigure"
MAC_ENDPOINTS = ["/api/captiveportal/settings/searchZones", "/api/captiveportal/settings/getZone"]


def _format_mac(norm):
    return ":".join(norm[i:i+2] for i in range(0, 12, 2))


def desired_macs(fetcher=None):
    fetcher = fetcher or DataFetcher()
    result, seen, conflicts = [], set(), []
    for row in fetcher.fetch("captiveportal_MACs"):
        sno = row[0].strip()
        mac = row[1].strip()
        descr = row[2].strip() if len(row) > 2 else ""
        if not sno:
            continue
        norm = normalize_mac(mac)
        if len(norm) != 12:
            conflicts.append({"type": "invalid_mac", "sno": sno, "mac": mac})
            continue
        if norm in seen:
            conflicts.append({"type": "duplicate_mac", "sno": sno, "mac": mac})
            continue
        seen.add(norm)
        result.append({
            "sno": sno,
            "mac": mac,
            "normalized_mac": norm,
            "formatted_mac": _format_mac(norm),
            "description": descr,
        })
    return result, conflicts


def build_captive_portal_mac_plan(config, zones_payload, mac_payload=None, fetcher=None, endpoint_status="UNAVAILABLE"):
    desired, conflicts = desired_macs(fetcher)
    zname = zone_name(config)
    zone_matches = [
        r for r in rows(zones_payload)
        if str(r.get("zone", r.get("description", r.get("name", "")))).lower() == zname.lower()
    ]
    if not zone_matches:
        conflicts.append({"type": "missing_captive_portal_zone", "zone": zname, "dependency": "Module 20"})

    if endpoint_status == "UNAVAILABLE":
        conflicts.append({"type": "missing_allowed_mac_api", "message": "Allowed MAC API endpoint is unavailable on this OPNsense system."})

    # Extract current allowed MACs from matching zone
    current_mac_set = set()
    zone_uuid = zone_matches[0].get("uuid") if zone_matches else None
    if zone_matches:
        raw_macs = zone_matches[0].get("allowedMACAddresses", "")
        if isinstance(raw_macs, dict):
            current_mac_set = {normalize_mac(k) for k in raw_macs.keys() if normalize_mac(k)}
        elif isinstance(raw_macs, str):
            for m in raw_macs.split(","):
                norm = normalize_mac(m.strip())
                if norm:
                    current_mac_set.add(norm)

    if isinstance(mac_payload, dict):
        # Could also be getZone payload
        zm = mac_payload.get("zone", {}).get("allowedMACAddresses", {})
        if isinstance(zm, dict):
            for k in zm.keys():
                norm = normalize_mac(k)
                if norm:
                    current_mac_set.add(norm)

    diff = [
        {"mac": item["formatted_mac"], "decision": "NO_OP" if item["normalized_mac"] in current_mac_set else "CREATE"}
        for item in desired
    ]

    status = (
        "BLOCKED_DEPENDENCY"
        if any(c["type"].startswith("missing_") for c in conflicts)
        else ("BLOCKED_INPUT_DATA" if conflicts else ("NO_OP" if all(d["decision"] == "NO_OP" for d in diff) else "DRY_RUN_READY"))
    )

    return {
        "status": status,
        "pfSense_intent": "Create Captive Portal allowed MAC entries from workbook.",
        "zone": zname,
        "zone_uuid": zone_uuid,
        "desired_count": len(desired),
        "desired_macs": desired,
        "diff": diff,
        "conflicts": conflicts,
        "api_paths": {
            "zone_search": ZONE_SEARCH_ENDPOINT,
            "zone_get": CP_GET_ZONE_ENDPOINT + "/{uuid}",
            "zone_set": CP_SET_ZONE_ENDPOINT + "/{uuid}",
            "reconfigure": CP_RECONFIGURE_ENDPOINT,
        },
        "rollback_plan": "revert allowedMACAddresses to previous state if write fails",
    }


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for Captive Portal MAC discovery.")

    api = require_api(context)
    try:
        zones_payload = api.get(ZONE_SEARCH_ENDPOINT)
    except Exception as exc:
        return ModuleResult(MODULE_NAME, "BLOCKED_SCHEMA", False, "Captive Portal zones search endpoint is unavailable.", {"error": str(exc)})

    # Fetch live zone detail if zone exists
    zname = zone_name(config)
    zone_matches = [
        r for r in rows(zones_payload)
        if str(r.get("zone", r.get("description", r.get("name", "")))).lower() == zname.lower()
    ]
    zone_detail = None
    if zone_matches:
        try:
            zone_detail = api.get(f"{CP_GET_ZONE_ENDPOINT}/{zone_matches[0]['uuid']}")
        except Exception:
            pass

    plan = build_captive_portal_mac_plan(config, zones_payload, zone_detail, endpoint_status="LIVE_VERIFIED")
    plan["approval_gate"] = approval_gate(config, config.module_approvals.captive_portal_macs_approved, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan

    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else (plan["status"] if plan["status"].startswith("BLOCKED") else "DRY_RUN")
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(
            MODULE_NAME,
            status,
            False,
            "Captive Portal MAC plan generated; no writes performed.",
            {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(ZONE_SEARCH_ENDPOINT)]},
        )

    # Gate open — production write
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "Captive Portal allowed MACs already match desired state.", {"plan": redact(plan)})

    zone_uuid = plan["zone_uuid"]
    if not zone_uuid:
        raise RuntimeError(f"Cannot update allowed MACs: zone '{zname}' UUID not found.")

    try:
        # Collect existing MACs from zone
        existing_macs = set()
        if zone_detail:
            raw = zone_detail.get("zone", {}).get("allowedMACAddresses", {})
            if isinstance(raw, dict):
                for k in raw.keys():
                    if normalize_mac(k):
                        existing_macs.add(k.strip())
            elif isinstance(raw, str):
                for m in raw.split(","):
                    if normalize_mac(m.strip()):
                        existing_macs.add(m.strip())

        # Merge with desired MACs
        for item in plan["desired_macs"]:
            existing_macs.add(item["formatted_mac"])

        payload = {
            "zone": {
                "allowedMACAddresses": ",".join(sorted(existing_macs)),
            }
        }
        resp = api.post(f"{CP_SET_ZONE_ENDPOINT}/{zone_uuid}", payload)
        if resp.get("result") != "saved":
            raise RuntimeError(f"Failed to update allowed MACs on zone {zname} ({zone_uuid}): {resp}")

        api.post(CP_RECONFIGURE_ENDPOINT)
        logger.info("captive_portal_reconfigured_macs zone=%s total_macs=%s", zname, len(existing_macs))

        time.sleep(1)

        # Read-back verification
        after_zones = api.get(ZONE_SEARCH_ENDPOINT)
        after_detail = api.get(f"{CP_GET_ZONE_ENDPOINT}/{zone_uuid}")
        after_plan = build_captive_portal_mac_plan(config, after_zones, after_detail, endpoint_status="LIVE_VERIFIED")

        if after_plan["status"] == "NO_OP":
            logger.info("module_complete module=%s status=PASS changed=True mac_count=%s", MODULE_NAME, len(plan["desired_macs"]))
            return ModuleResult(
                MODULE_NAME,
                "PASS",
                True,
                f"Captive Portal allowed MAC addresses written and verified ({len(plan['desired_macs'])} desired MACs).",
                {"total_macs_in_zone": len(existing_macs), "after_plan_status": after_plan["status"]},
            )
        else:
            unresolved = [d for d in after_plan["diff"] if d["decision"] != "NO_OP"]
            raise VerificationError(f"Post-write verification failed; unresolved MACs: {unresolved}")

    except Exception as exc:
        logger.error("captive_portal_mac_write_failed error=%s", exc)
        raise


if __name__ == "__main__":
    print(run())
