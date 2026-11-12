import ipaddress
import time
import re

from libs.a_00_includes_config import load_config
from libs.a_00_includes_datafetcher import DataFetcher
from libs.a_00_includes_functions import ModuleResult, build_context, redact, require_api, verified_endpoint_note

MODULE_NAME = "10_dhcp_static_mappings"
KEA_SEARCH_SUBNET_ENDPOINT = "/api/kea/dhcpv4/searchSubnet"
KEA_SEARCH_RESERVATION_ENDPOINT = "/api/kea/dhcpv4/searchReservation"
KEA_GET_RESERVATION_ENDPOINT = "/api/kea/dhcpv4/getReservation"
KEA_ADD_RESERVATION_ENDPOINT = "/api/kea/dhcpv4/addReservation"
KEA_SET_RESERVATION_ENDPOINT = "/api/kea/dhcpv4/setReservation"
KEA_DEL_RESERVATION_ENDPOINT = "/api/kea/dhcpv4/delReservation"
KEA_RECONFIGURE_ENDPOINT = "/api/kea/service/reconfigure"
MAC_RE = re.compile(r"^[0-9a-f]{2}(:[0-9a-f]{2}){5}$", re.I)

CRITICAL_HOSTS = {
    "proxmoxA": {"mac": None, "ip": "192.168.1.20"},
    "proxmoxj": {"mac": None, "ip": "192.168.1.21"},
    "Legend": {"mac": None, "ip": "192.168.1.25"},
    "Tulip": {"mac": None, "ip": "192.168.1.26"},
    "xamppserver": {"mac": None, "ip": "192.168.1.30"},
}


def _desired_from_rows(rows):
    desired = []
    for row in rows:
        sno = row[0] if len(row) > 0 else ""
        if not sno:
            continue
        desired.append({
            "sno": sno,
            "mac": (row[1] if len(row) > 1 else "").strip().lower(),
            "client_id": (row[2] if len(row) > 2 else "").strip(),
            "ipaddr": (row[3] if len(row) > 3 else "").strip(),
            "hostname": (row[4] if len(row) > 4 else "").strip(),
            "description": (row[5] if len(row) > 5 else "").strip(),
        })
    return desired


def _current_by_mac(payload):
    current = {}
    for row in payload.get("rows", []) if isinstance(payload, dict) else []:
        mac = str(row.get("hw_address", row.get("mac", row.get("hw-address", "")))).strip().lower()
        if mac:
            current[mac] = row
    return current


def _validate_desired(config, desired):
    conflicts = []
    macs = {}
    ips = {}
    lan_network = ipaddress.ip_network(str(config.lan_ip) + "/" + str(config.lan_subnet_bits), strict=False)
    dhcp_start = ipaddress.ip_address(config.dhcp.range_start)
    dhcp_end = ipaddress.ip_address(config.dhcp.range_end)
    for item in desired:
        if not MAC_RE.match(item["mac"]):
            conflicts.append({"type": "invalid_mac", "sno": item["sno"], "mac": item["mac"]})
        parsed_ip = None
        try:
            parsed_ip = ipaddress.ip_address(item["ipaddr"])
        except ValueError:
            conflicts.append({"type": "invalid_ip", "sno": item["sno"], "ipaddr": item["ipaddr"]})
        if parsed_ip is not None and parsed_ip not in lan_network:
            conflicts.append({"type": "mapping_outside_lan_subnet", "sno": item["sno"], "mac": item["mac"], "ipaddr": item["ipaddr"], "lan_network": str(lan_network)})
        if parsed_ip is not None and dhcp_start <= parsed_ip <= dhcp_end:
            conflicts.append({"type": "mapping_inside_dynamic_pool", "sno": item["sno"], "mac": item["mac"], "ipaddr": item["ipaddr"], "dhcp_range": str(dhcp_start) + "-" + str(dhcp_end)})
        if item["mac"] in macs:
            conflicts.append({"type": "duplicate_desired_mac", "mac": item["mac"], "rows": [macs[item["mac"]], item["sno"]]})
        macs[item["mac"]] = item["sno"]
        if item["ipaddr"] in ips:
            conflicts.append({"type": "duplicate_desired_ip", "ipaddr": item["ipaddr"], "rows": [ips[item["ipaddr"]], item["sno"]]})
        ips[item["ipaddr"]] = item["sno"]
    return conflicts


def _payload_for(item, subnet_uuid="<subnet_uuid>"):
    res = {
        "subnet": subnet_uuid,
        "hw_address": item["mac"],
        "ip_address": item["ipaddr"],
        "hostname": item["hostname"],
        "description": item.get("description", ""),
    }
    return {"reservation": res}


def _matching_subnet(config, subnets):
    desired_network = str(ipaddress.ip_network(str(config.lan_ip) + "/" + str(config.lan_subnet_bits), strict=False))
    for row in subnets:
        subnet_value = str(row.get("subnet", row.get("network", ""))).strip()
        if subnet_value == desired_network:
            return row
    if len(subnets) == 1 and not str(subnets[0].get("subnet", subnets[0].get("network", ""))).strip():
        return subnets[0]
    return None


def _conflict_summary(conflicts):
    summary = {}
    for item in conflicts:
        key = item.get("type", "unknown")
        summary[key] = summary.get(key, 0) + 1
    return summary


def build_dhcp_mappings_plan(config, subnet_payload, reservation_payload, workbook_rows, allow_updates=False):
    desired = _desired_from_rows(workbook_rows)
    conflicts = _validate_desired(config, desired)
    current = _current_by_mac(reservation_payload)
    subnets = subnet_payload.get("rows", []) if isinstance(subnet_payload, dict) else []
    matching_subnet = _matching_subnet(config, subnets)
    if not matching_subnet:
        conflicts.append({"type": "missing_kea_subnet", "interface": config.dhcp.interface, "desired_subnet": str(ipaddress.ip_network(str(config.lan_ip) + "/" + str(config.lan_subnet_bits), strict=False)), "message": "Cannot map reservations without a verified matching Kea subnet UUID."})
    subnet_uuid = matching_subnet.get("uuid") if matching_subnet else "<subnet_uuid>"
    diff = []
    for item in desired:
        row = current.get(item["mac"])
        if row is None:
            diff.append({"mac": item["mac"], "ipaddr": item["ipaddr"], "hostname": item["hostname"], "decision": "CREATE", "payload": _payload_for(item, subnet_uuid)})
            continue
        current_ip = str(row.get("ip_address", row.get("ipaddr", ""))).strip()
        uuid = row.get("uuid")
        if current_ip == item["ipaddr"]:
            diff.append({"mac": item["mac"], "decision": "NO_OP", "uuid": uuid, "current_ip": current_ip})
        elif uuid and allow_updates:
            diff.append({"mac": item["mac"], "ipaddr": item["ipaddr"], "hostname": item["hostname"], "decision": "UPDATE", "uuid": uuid, "current_ip": current_ip, "desired_ip": item["ipaddr"], "payload": _payload_for(item, subnet_uuid)})
        else:
            conflicts.append({"type": "reservation_mac_collision", "mac": item["mac"], "current_ip": current_ip, "desired_ip": item["ipaddr"], "message": "MAC address identity exists with different IP; no blind overwrite."})
            diff.append({"mac": item["mac"], "decision": "CONFLICT", "uuid": uuid, "current_ip": current_ip, "desired_ip": item["ipaddr"]})
    if conflicts:
        status = "BLOCKED_DEPENDENCY" if any(item.get("type") == "missing_kea_subnet" for item in conflicts) else "BLOCKED_SCHEMA_VERIFICATION"
    else:
        status = "NO_OP" if all(row["decision"] == "NO_OP" for row in diff) else "DRY_RUN_READY"
    return {"status": status, "desired_count": len(desired), "current_count": len(current), "subnet_count": len(subnets), "matching_subnet_uuid": subnet_uuid if matching_subnet else "", "diff": diff, "conflicts": conflicts, "conflict_summary": _conflict_summary(conflicts), "api_paths": {"search_subnet": KEA_SEARCH_SUBNET_ENDPOINT, "search_reservation": KEA_SEARCH_RESERVATION_ENDPOINT, "get_template": KEA_GET_RESERVATION_ENDPOINT, "add": KEA_ADD_RESERVATION_ENDPOINT, "set": KEA_SET_RESERVATION_ENDPOINT + "/{uuid}", "delete": KEA_DEL_RESERVATION_ENDPOINT + "/{uuid}", "reconfigure": KEA_RECONFIGURE_ENDPOINT}, "rollback_plan": "delete newly-created reservations only by verified UUID/MAC; restore captured rows for approved updates"}


def _approval_gate(config, conflicts):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not config.module_approvals.dhcp_mappings_approved:
        reasons.append("dhcp_mappings_approved is false")
    if conflicts:
        reasons.append("plan has conflicts")
    return {"allowed": (not config.dry_run) and (not config.api.read_only) and config.module_approvals.dhcp_mappings_approved and not conflicts, "reasons": reasons}


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for DHCP static mapping discovery.")
    api = require_api(context)
    rows = DataFetcher().fetch("DHCPs")
    subnet_payload = api.get(KEA_SEARCH_SUBNET_ENDPOINT)
    reservation_payload = api.get(KEA_SEARCH_RESERVATION_ENDPOINT)
    api.get(KEA_GET_RESERVATION_ENDPOINT)
    plan = build_dhcp_mappings_plan(config, subnet_payload, reservation_payload, rows, allow_updates=config.module_approvals.dhcp_mappings_approved)
    plan["approval_gate"] = _approval_gate(config, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan

    if not plan["approval_gate"]["allowed"]:
        if plan["status"] == "NO_OP":
            status = "PASS"
        elif plan["conflicts"]:
            status = "BLOCKED_DEPENDENCY" if any(c.get("type") == "missing_kea_subnet" for c in plan["conflicts"]) else "BLOCKED_SCHEMA_VERIFICATION"
        else:
            status = "DRY_RUN"
        logger.info("module_complete module=%s status=%s plan_status=%s desired=%s", MODULE_NAME, status, plan["status"], plan["desired_count"])
        return ModuleResult(MODULE_NAME, status, False, "DHCP static mapping plan generated; no writes performed.", {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(KEA_SEARCH_SUBNET_ENDPOINT), verified_endpoint_note(KEA_SEARCH_RESERVATION_ENDPOINT), verified_endpoint_note(KEA_GET_RESERVATION_ENDPOINT)]})

    # Gate open — production write
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "DHCP static mappings already match desired state.", {"plan": redact(plan)})

    created = []
    updated = []
    try:
        for item in plan["diff"]:
            if item["decision"] == "CREATE":
                resp = api.post(KEA_ADD_RESERVATION_ENDPOINT, item["payload"])
                if resp.get("result") != "saved":
                    raise RuntimeError(f"Failed to create Kea DHCP reservation for {item['mac']}: {resp}")
                uuid = resp.get("uuid", "")
                created.append({"mac": item["mac"], "ip": item["ipaddr"], "hostname": item["hostname"], "uuid": uuid})
                logger.info("dhcp_reservation_created mac=%s ip=%s uuid=%s", item["mac"], item["ipaddr"], uuid)
            elif item["decision"] == "UPDATE":
                resp = api.post(KEA_SET_RESERVATION_ENDPOINT + "/" + item["uuid"], item["payload"])
                if resp.get("result") != "saved":
                    raise RuntimeError(f"Failed to update Kea DHCP reservation for {item['mac']}: {resp}")
                updated.append({"mac": item["mac"], "uuid": item["uuid"], "old_ip": item["current_ip"], "new_ip": item["desired_ip"]})
                logger.info("dhcp_reservation_updated mac=%s uuid=%s old=%s new=%s", item["mac"], item["uuid"], item["current_ip"], item["desired_ip"])

        reconfigure = api.post(KEA_RECONFIGURE_ENDPOINT, {})
        time.sleep(3)  # Brief wait for Kea to apply reconfigured state before read-back
        logger.info("dhcp_reservation_reconfigure result=%s", reconfigure)

        # Read-back verification with explicit pagination
        after_subnet = api.get(KEA_SEARCH_SUBNET_ENDPOINT)
        after_reservation = api.post(KEA_SEARCH_RESERVATION_ENDPOINT, {"current": 1, "rowCount": 500, "searchPhrase": ""})
        after_plan = build_dhcp_mappings_plan(config, after_subnet, after_reservation, rows, allow_updates=config.module_approvals.dhcp_mappings_approved)
        changed = bool(created or updated)

        # Verify critical hosts
        after_current = _current_by_mac(after_reservation)
        critical_errors = []
        critical_hostnames = {"proxmoxa": "192.168.1.20", "proxmoxj": "192.168.1.21", "legend": "192.168.1.25", "tulip": "192.168.1.26", "xamppserver": "192.168.1.30"}
        for hostname_lower, expected_ip in critical_hostnames.items():
            matched = [r for r in after_reservation.get("rows", []) if str(r.get("hostname", "")).lower() == hostname_lower]
            if not matched:
                critical_errors.append({"hostname": hostname_lower, "error": "NOT_FOUND_IN_READ_BACK"})
            else:
                actual_ip = str(matched[0].get("ip_address", ""))
                if actual_ip != expected_ip:
                    critical_errors.append({"hostname": hostname_lower, "expected": expected_ip, "actual": actual_ip})

        if after_plan["status"] == "NO_OP" or all(i["decision"] == "NO_OP" for i in after_plan["diff"]):
            if critical_errors:
                logger.error("module_critical_host_mismatch module=%s errors=%s", MODULE_NAME, critical_errors)
                return ModuleResult(MODULE_NAME, "FAIL", changed, "DHCP mappings written but critical host verification failed.", {"critical_errors": critical_errors, "created": len(created), "updated": len(updated)})
            logger.info("module_complete module=%s status=PASS changed=%s created=%s updated=%s", MODULE_NAME, changed, len(created), len(updated))
            return ModuleResult(MODULE_NAME, "PASS", changed, f"DHCP static mappings written and verified. Created: {len(created)}, Updated: {len(updated)}.", {"created_count": len(created), "updated_count": len(updated), "critical_hosts_verified": True, "after_plan_status": after_plan["status"]})
        logger.error("module_verify_failed module=%s", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "FAIL", changed, "DHCP mapping write completed but read-back verification failed.", {"created": len(created), "updated": len(updated), "after_plan": redact(after_plan)})
    except Exception as exc:
        logger.error("module_write_failed module=%s error=%s", MODULE_NAME, exc)
        rollback = []
        for entry in created:
            uuid = entry.get("uuid")
            if uuid:
                try:
                    api.post(KEA_DEL_RESERVATION_ENDPOINT + "/" + uuid, {})
                    rollback.append({"mac": entry["mac"], "uuid": uuid, "status": "deleted"})
                except Exception as rb_exc:
                    rollback.append({"mac": entry["mac"], "uuid": uuid, "status": "rollback_failed", "error": str(rb_exc)})
        if rollback:
            try:
                api.post(KEA_RECONFIGURE_ENDPOINT, {})
            except Exception:
                pass
        return ModuleResult(MODULE_NAME, "FAIL", bool(created or updated), "DHCP reservation write failed: " + str(exc), {"rollback": rollback, "created": len(created), "updated": len(updated)})


if __name__ == "__main__":
    print(run())

