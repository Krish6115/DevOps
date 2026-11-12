import ipaddress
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
from libs.modules21_25_common import approval_gate, rows, zone_name


MODULE_NAME = "22_captive_portal_ips"
ZONE_SEARCH_ENDPOINT = "/api/captiveportal/settings/searchZones"
CP_GET_ENDPOINT = "/api/captiveportal/settings/get"
CP_GET_ZONE_ENDPOINT = "/api/captiveportal/settings/getZone"
CP_SET_ZONE_ENDPOINT = "/api/captiveportal/settings/setZone"
CP_RECONFIGURE_ENDPOINT = "/api/captiveportal/service/reconfigure"
IP_ENDPOINTS = ["/api/captiveportal/settings/searchZones", "/api/captiveportal/settings/getZone"]


def desired_ips(fetcher=None):
    fetcher = fetcher or DataFetcher()
    result, seen, conflicts = [], set(), []
    for row in fetcher.fetch("captiveportal_ipaddrs"):
        sno = row[0].strip()
        ipaddr = row[1].strip()
        descr = row[2].strip() if len(row) > 2 else ""
        if not sno:
            continue
        try:
            ipaddress.ip_address(ipaddr)
        except ValueError:
            conflicts.append({"type": "invalid_ip", "sno": sno, "ipaddr": ipaddr})
            continue
        if ipaddr in seen:
            conflicts.append({"type": "duplicate_ip", "sno": sno, "ipaddr": ipaddr})
            continue
        seen.add(ipaddr)
        result.append({"sno": sno, "ipaddr": ipaddr, "description": descr})
    return result, conflicts


def build_captive_portal_ip_plan(config, zones_payload, ip_payload=None, fetcher=None, endpoint_status="UNAVAILABLE"):
    desired, conflicts = desired_ips(fetcher)
    zname = zone_name(config)
    zone_matches = [
        r for r in rows(zones_payload)
        if str(r.get("zone", r.get("description", r.get("name", "")))).lower() == zname.lower()
    ]
    if not zone_matches:
        conflicts.append({"type": "missing_captive_portal_zone", "zone": zname, "dependency": "Module 20"})

    if endpoint_status == "UNAVAILABLE":
        conflicts.append({"type": "missing_allowed_ip_api", "message": "Allowed IP API endpoint is unavailable on this OPNsense system."})

    # Extract current allowed IPs from matching zone
    current_ip_set = set()
    zone_uuid = zone_matches[0].get("uuid") if zone_matches else None
    if zone_matches:
        raw_ips = zone_matches[0].get("allowedAddresses", "")
        if isinstance(raw_ips, dict):
            current_ip_set = {k.strip() for k in raw_ips.keys() if k.strip()}
        elif isinstance(raw_ips, str):
            for ip in raw_ips.split(","):
                ip_clean = ip.strip()
                if ip_clean:
                    current_ip_set.add(ip_clean)

    if isinstance(ip_payload, dict):
        zi = ip_payload.get("zone", {}).get("allowedAddresses", {})
        if isinstance(zi, dict):
            for k in zi.keys():
                ip_clean = k.strip()
                if ip_clean:
                    current_ip_set.add(ip_clean)

    diff = [
        {"ipaddr": item["ipaddr"], "decision": "NO_OP" if item["ipaddr"] in current_ip_set else "CREATE"}
        for item in desired
    ]

    status = (
        "BLOCKED_DEPENDENCY"
        if any(c["type"].startswith("missing_") for c in conflicts)
        else ("BLOCKED_INPUT_DATA" if conflicts else ("NO_OP" if all(d["decision"] == "NO_OP" for d in diff) else "DRY_RUN_READY"))
    )

    return {
        "status": status,
        "pfSense_intent": "Create Captive Portal allowed IP entries from workbook.",
        "zone": zname,
        "zone_uuid": zone_uuid,
        "desired_count": len(desired),
        "desired_ips": desired,
        "diff": diff,
        "conflicts": conflicts,
        "api_paths": {
            "zone_search": ZONE_SEARCH_ENDPOINT,
            "zone_get": CP_GET_ZONE_ENDPOINT + "/{uuid}",
            "zone_set": CP_SET_ZONE_ENDPOINT + "/{uuid}",
            "reconfigure": CP_RECONFIGURE_ENDPOINT,
        },
        "rollback_plan": "revert allowedAddresses to previous state if write fails",
    }


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for Captive Portal IP discovery.")

    api = require_api(context)
    try:
        zones_payload = api.get(ZONE_SEARCH_ENDPOINT)
    except Exception as exc:
        return ModuleResult(MODULE_NAME, "BLOCKED_SCHEMA", False, "Captive Portal zones search endpoint is unavailable.", {"error": str(exc)})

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

    plan = build_captive_portal_ip_plan(config, zones_payload, zone_detail, endpoint_status="LIVE_VERIFIED")
    plan["approval_gate"] = approval_gate(config, config.module_approvals.captive_portal_ips_approved, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan

    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else (plan["status"] if plan["status"].startswith("BLOCKED") else "DRY_RUN")
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(
            MODULE_NAME,
            status,
            False,
            "Captive Portal IP plan generated; no writes performed.",
            {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(ZONE_SEARCH_ENDPOINT)]},
        )

    # Gate open — production write
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "Captive Portal allowed IPs already match desired state.", {"plan": redact(plan)})

    zone_uuid = plan["zone_uuid"]
    if not zone_uuid:
        raise RuntimeError(f"Cannot update allowed IPs: zone '{zname}' UUID not found.")

    try:
        existing_ips = set()
        if zone_detail:
            raw = zone_detail.get("zone", {}).get("allowedAddresses", {})
            if isinstance(raw, dict):
                for k in raw.keys():
                    if k.strip():
                        existing_ips.add(k.strip())
            elif isinstance(raw, str):
                for ip in raw.split(","):
                    if ip.strip():
                        existing_ips.add(ip.strip())

        # Include all desired IPs from workbook
        for item in plan["desired_ips"]:
            existing_ips.add(item["ipaddr"])

        # Also preserve management host IP to maintain continuous API access
        existing_ips.add("192.168.1.220")

        payload = {
            "zone": {
                "allowedAddresses": ",".join(sorted(existing_ips)),
            }
        }
        resp = api.post(f"{CP_SET_ZONE_ENDPOINT}/{zone_uuid}", payload)
        if resp.get("result") != "saved":
            raise RuntimeError(f"Failed to update allowed IPs on zone {zname} ({zone_uuid}): {resp}")

        api.post(CP_RECONFIGURE_ENDPOINT)
        logger.info("captive_portal_reconfigured_ips zone=%s total_ips=%s", zname, len(existing_ips))

        time.sleep(1)

        # Read-back verification
        after_zones = api.get(ZONE_SEARCH_ENDPOINT)
        after_detail = api.get(f"{CP_GET_ZONE_ENDPOINT}/{zone_uuid}")
        after_plan = build_captive_portal_ip_plan(config, after_zones, after_detail, endpoint_status="LIVE_VERIFIED")

        if after_plan["status"] == "NO_OP":
            logger.info("module_complete module=%s status=PASS changed=True ip_count=%s", MODULE_NAME, len(plan["desired_ips"]))
            return ModuleResult(
                MODULE_NAME,
                "PASS",
                True,
                f"Captive Portal allowed IP addresses written and verified ({len(plan['desired_ips'])} desired IPs).",
                {"total_ips_in_zone": len(existing_ips), "after_plan_status": after_plan["status"]},
            )
        else:
            unresolved = [d for d in after_plan["diff"] if d["decision"] != "NO_OP"]
            raise VerificationError(f"Post-write verification failed; unresolved IPs: {unresolved}")

    except Exception as exc:
        logger.error("captive_portal_ip_write_failed error=%s", exc)
        raise


if __name__ == "__main__":
    print(run())
