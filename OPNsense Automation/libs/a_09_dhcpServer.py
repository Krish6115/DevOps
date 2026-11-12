import ipaddress

from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import ModuleResult, build_context, redact, require_api, verified_endpoint_note

MODULE_NAME = "09_dhcp_server"
KEA_GET_ENDPOINT = "/api/kea/dhcpv4/get"
KEA_GET_SUBNET_ENDPOINT = "/api/kea/dhcpv4/getSubnet"
KEA_SEARCH_SUBNET_ENDPOINT = "/api/kea/dhcpv4/searchSubnet"
KEA_ADD_SUBNET_ENDPOINT = "/api/kea/dhcpv4/addSubnet"
KEA_SET_SUBNET_ENDPOINT = "/api/kea/dhcpv4/setSubnet"
KEA_DEL_SUBNET_ENDPOINT = "/api/kea/dhcpv4/delSubnet"
KEA_SET_ENDPOINT = "/api/kea/dhcpv4/set"
KEA_RECONFIGURE_ENDPOINT = "/api/kea/service/reconfigure"
DNSMASQ_GET_ENDPOINT = "/api/dnsmasq/settings/get"


def detect_dhcp_backend(kea_payload):
    if isinstance(kea_payload, dict) and "dhcpv4" in kea_payload:
        return "kea"
    return "unknown"


def _selected_interfaces(options):
    if not isinstance(options, dict):
        return []
    return sorted([key for key, value in options.items() if isinstance(value, dict) and str(value.get("selected", "0")) in ("1", "true", "True")])


def _lan_network(config):
    return ipaddress.ip_network(str(config.lan_ip) + "/" + str(config.lan_subnet_bits), strict=False)


def _normalize_subnet_rows(subnet_payload):
    rows = subnet_payload.get("rows", []) if isinstance(subnet_payload, dict) else []
    normalized = []
    for row in rows:
        subnet = str(row.get("subnet", row.get("network", ""))).strip()
        normalized.append({
            "uuid": row.get("uuid", row.get("__uuid", "")),
            "subnet": subnet,
            "description": str(row.get("description", "")).strip(),
            "raw": row,
        })
    return normalized


def find_matching_subnet(config, subnet_payload):
    desired = str(_lan_network(config))
    for row in _normalize_subnet_rows(subnet_payload):
        if row["subnet"] == desired:
            return row
    return None


def _selected_copy(options, selected_names):
    result = {}
    if isinstance(options, dict):
        for key, value in options.items():
            item = dict(value) if isinstance(value, dict) else {"value": str(value)}
            item["selected"] = 1 if key in selected_names else 0
            result[key] = item
    for name in selected_names:
        result.setdefault(name, {"selected": 1, "value": name.upper()})
    return result


def _list_option(values):
    result = {"": {"selected": 0, "value": ""}}
    for value in values:
        result[value] = {"selected": 1, "value": value}
    return result


def build_kea_general_payload(config, kea_payload):
    general = kea_payload.get("dhcpv4", {}).get("general", {}) if isinstance(kea_payload, dict) else {}
    payload_general = dict(general)
    payload_general["enabled"] = "1"
    payload_general["interfaces"] = _selected_copy(general.get("interfaces", {}), [config.dhcp.interface])
    payload_general["valid_lifetime"] = str(config.dhcp.default_lease_time)
    payload_general.setdefault("fwrules", "1")
    payload_general.setdefault("manual_config", "0")
    return {"dhcpv4": {"general": payload_general}}


def build_kea_subnet_payload(config, template_payload=None):
    template = {}
    if isinstance(template_payload, dict):
        template = template_payload.get("subnet4", {}) if isinstance(template_payload.get("subnet4", {}), dict) else {}
    subnet4 = dict(template)
    network = _lan_network(config)
    subnet4["subnet"] = str(network)
    subnet4["description"] = "LAN"
    subnet4["valid_lifetime"] = str(config.dhcp.default_lease_time)
    subnet4["pools"] = str(config.dhcp.range_start) + "-" + str(config.dhcp.range_end)
    subnet4["option_data_autocollect"] = "0"
    subnet4["option_data"] = dict(subnet4.get("option_data", {})) if isinstance(subnet4.get("option_data", {}), dict) else {}
    subnet4["option_data"]["routers"] = _list_option([config.lan_ip])
    subnet4["option_data"]["domain_name_servers"] = _list_option(config.dns_servers)
    subnet4["option_data"]["domain_name"] = config.domain
    subnet4.setdefault("match-client-id", "1")
    return {"subnet4": subnet4}


def _validate_dhcp_config(config):
    conflicts = []
    try:
        network = _lan_network(config)
        start = ipaddress.ip_address(config.dhcp.range_start)
        end = ipaddress.ip_address(config.dhcp.range_end)
        gateway = ipaddress.ip_address(config.lan_ip)
        if start > end:
            conflicts.append({"type": "invalid_range", "message": "range_start is greater than range_end"})
        if start not in network or end not in network:
            conflicts.append({"type": "range_outside_lan_subnet", "range": str(start) + "-" + str(end), "lan_network": str(network)})
        if start <= gateway <= end:
            conflicts.append({"type": "gateway_inside_dhcp_pool", "gateway": str(gateway), "range": str(start) + "-" + str(end)})
    except ValueError as exc:
        conflicts.append({"type": "invalid_dhcp_ip", "message": str(exc)})
    if config.dhcp.default_lease_time <= 0 or config.dhcp.max_lease_time <= 0:
        conflicts.append({"type": "invalid_lease_time"})
    if config.dhcp.default_lease_time > config.dhcp.max_lease_time:
        conflicts.append({"type": "invalid_lease_order", "message": "default lease time must not exceed max lease time"})
    return conflicts


def _schema_fields_from_template(template_payload):
    subnet = template_payload.get("subnet4", {}) if isinstance(template_payload, dict) else {}
    option_data = subnet.get("option_data", {}) if isinstance(subnet, dict) else {}
    return {
        "subnet4_fields": sorted(subnet.keys()) if isinstance(subnet, dict) else [],
        "option_data_fields": sorted(option_data.keys()) if isinstance(option_data, dict) else [],
        "has_required_subnet_fields": all(field in subnet for field in ("subnet", "pools", "option_data", "option_data_autocollect")) if isinstance(subnet, dict) else False,
    }


DNSMASQ_DEL_RANGE_ENDPOINT = "/api/dnsmasq/settings/delRange"
DNSMASQ_SEARCH_RANGE_ENDPOINT = "/api/dnsmasq/settings/searchRange"
DNSMASQ_RECONFIGURE_ENDPOINT = "/api/dnsmasq/service/reconfigure"
KEA_SERVICE_STATUS_ENDPOINT = "/api/kea/service/status"


def _dnsmasq_dhcp_ranges_for_interface(dnsmasq_payload, interface):
    ranges = []
    dnsmasq = dnsmasq_payload.get("dnsmasq", {}) if isinstance(dnsmasq_payload, dict) else {}
    dhcp_ranges = dnsmasq.get("dhcp_ranges", {}) if isinstance(dnsmasq.get("dhcp_ranges", {}), dict) else {}
    for uuid, row in dhcp_ranges.items():
        options = row.get("interface", {}) if isinstance(row, dict) else {}
        selected = False
        if isinstance(options, dict) and interface in options and isinstance(options[interface], dict):
            selected = str(options[interface].get("selected", "0")) in ("1", "true", "True")
        if selected:
            start = str(row.get("start_addr", "")).strip()
            end = str(row.get("end_addr", "")).strip()
            try:
                ipaddress.ip_address(start)
                ipaddress.ip_address(end)
                family = "ipv4" if ":" not in start and ":" not in end else "ipv6"
            except ValueError:
                family = "unknown"
            ranges.append({"uuid": uuid, "interface": interface, "start_addr": start, "end_addr": end, "family": family})
    return ranges


def build_dhcp_server_plan(config, kea_payload, subnet_payload, subnet_template=None, dnsmasq_payload=None):
    backend = detect_dhcp_backend(kea_payload)
    conflicts = _validate_dhcp_config(config)
    warnings = []
    dnsmasq_ranges = _dnsmasq_dhcp_ranges_for_interface(dnsmasq_payload or {}, config.dhcp.interface)
    active_dnsmasq_ipv4 = [item for item in dnsmasq_ranges if item["family"] == "ipv4"]
    dnsmasq_cleanup = []
    if active_dnsmasq_ipv4:
        conflicts.append({"type": "active_dnsmasq_dhcp_on_interface", "interface": config.dhcp.interface, "ranges": active_dnsmasq_ipv4, "message": "Dnsmasq DHCP has active IPv4 ranges on the interface; automation will deconflict and remove them when approved to standardize on Kea."})
        warnings.append({"type": "overlapping_dnsmasq_dhcp_detected", "interface": config.dhcp.interface, "ranges": active_dnsmasq_ipv4, "message": "Dnsmasq DHCP has active IPv4 ranges on the interface; automation will decommission them to standardize on Kea."})
        for item in active_dnsmasq_ipv4:
            dnsmasq_cleanup.append({"action": "DELETE_RANGE", "uuid": item["uuid"], "interface": item["interface"], "range": item["start_addr"] + "-" + item["end_addr"]})
    if backend != "kea":
        conflicts.append({"type": "unknown_dhcp_backend", "message": "Kea DHCPv4 schema was not returned."})
    general = kea_payload.get("dhcpv4", {}).get("general", {}) if isinstance(kea_payload, dict) else {}
    subnets = _normalize_subnet_rows(subnet_payload)
    matching_subnet = find_matching_subnet(config, subnet_payload)
    desired_subnet = str(_lan_network(config))
    current = {
        "backend": backend,
        "enabled": str(general.get("enabled", "")),
        "interfaces": _selected_interfaces(general.get("interfaces", {})),
        "valid_lifetime": str(general.get("valid_lifetime", "")),
        "subnet_count": len(subnets),
        "matching_subnet_uuid": matching_subnet.get("uuid") if matching_subnet else "",
        "matching_subnet": matching_subnet.get("subnet") if matching_subnet else "",
    }
    desired = {
        "backend": "kea",
        "enabled": "1",
        "interfaces": [config.dhcp.interface],
        "default_lease_time": str(config.dhcp.default_lease_time),
        "max_lease_time": str(config.dhcp.max_lease_time),
        "subnet": desired_subnet,
        "range_start": config.dhcp.range_start,
        "range_end": config.dhcp.range_end,
        "gateway": config.lan_ip,
        "dns_servers": config.dns_servers,
    }
    schema = _schema_fields_from_template(subnet_template or {})
    if not schema["has_required_subnet_fields"]:
        conflicts.append({"type": "unverified_subnet_template", "message": "Live getSubnet template did not expose the required Kea subnet fields."})
    if subnets and not matching_subnet:
        conflicts.append({"type": "missing_matching_lan_subnet", "desired_subnet": desired_subnet, "existing_subnets": [row["subnet"] for row in subnets]})
    if not subnets:
        warnings.append({"type": "missing_kea_subnet", "interface": config.dhcp.interface, "message": "Kea has no DHCPv4 subnet/pool yet; dry-run plans a create operation using the verified subnet4 template."})
    if str(config.dhcp.default_lease_time) != str(config.dhcp.max_lease_time):
        warnings.append({"type": "kea_lifetime_mapping", "message": "OPNsense Kea exposes general/subnet valid_lifetime; pfSense deftime/maxtime cannot be represented as two separate fields in the verified Kea model."})
    changes = []
    if current["enabled"] != desired["enabled"]:
        changes.append({"field": "enabled", "current": current["enabled"], "desired": desired["enabled"], "payload_scope": "dhcpv4.general"})
    if config.dhcp.interface not in current["interfaces"]:
        changes.append({"field": "interfaces", "current": current["interfaces"], "desired_contains": config.dhcp.interface, "payload_scope": "dhcpv4.general.interfaces"})
    if current["valid_lifetime"] != str(config.dhcp.default_lease_time):
        changes.append({"field": "valid_lifetime", "current": current["valid_lifetime"], "desired": str(config.dhcp.default_lease_time), "payload_scope": "dhcpv4.general.valid_lifetime"})
    if not matching_subnet:
        changes.append({"field": "subnet4", "decision": "CREATE", "desired_subnet": desired_subnet, "payload_scope": "subnet4"})
    if dnsmasq_cleanup:
        changes.append({"field": "dnsmasq_dhcp_ranges", "decision": "REMOVE_OVERLAPPING_RANGES", "ranges": dnsmasq_cleanup})
    status = "BLOCKED_SCHEMA_VERIFICATION" if conflicts else ("NO_OP" if not changes else "DRY_RUN_READY")
    approved = (not config.dry_run) and (not config.api.read_only) and config.module_approvals.dhcp_server_approved and not conflicts
    return {
        "status": status,
        "backend": backend,
        "current_state": current,
        "desired_state": desired,
        "changes": changes,
        "conflicts": conflicts,
        "warnings": warnings,
        "schema": schema,
        "dnsmasq_cleanup": dnsmasq_cleanup,
        "payloads": {
            "set_general": build_kea_general_payload(config, kea_payload),
            "add_subnet": build_kea_subnet_payload(config, subnet_template),
        },
        "approval_gate": {
            "allowed": approved,
            "reasons": [reason for reason in [
                "dry_run is enabled" if config.dry_run else "",
                "api.read_only is enabled" if config.api.read_only else "",
                "dhcp_server_approved is false" if not config.module_approvals.dhcp_server_approved else "",
                "conflicts present" if conflicts else "",
            ] if reason],
        },
        "api_paths": {
            "get": KEA_GET_ENDPOINT,
            "get_subnet_template": KEA_GET_SUBNET_ENDPOINT,
            "search_subnet": KEA_SEARCH_SUBNET_ENDPOINT,
            "add_subnet": KEA_ADD_SUBNET_ENDPOINT,
            "set_subnet": KEA_SET_SUBNET_ENDPOINT + "/{uuid}",
            "delete_subnet": KEA_DEL_SUBNET_ENDPOINT + "/{uuid}",
            "set_general": KEA_SET_ENDPOINT,
            "reconfigure": KEA_RECONFIGURE_ENDPOINT,
            "dnsmasq_del_range": DNSMASQ_DEL_RANGE_ENDPOINT + "/{uuid}",
            "dnsmasq_reconfigure": DNSMASQ_RECONFIGURE_ENDPOINT,
        },
        "rollback_plan": {
            "general": "restore captured dhcpv4.general payload and reconfigure after explicit approval",
            "subnet_create": "delete only a subnet UUID created by the same approved run after UUID/subnet/name verification",
            "subnet_update": "restore captured subnet4 payload for the verified UUID",
        },
        "dhcp_backend_safety": {"dnsmasq_ranges_on_interface": dnsmasq_ranges, "active_dnsmasq_ipv4_on_interface": active_dnsmasq_ipv4},
        "controlled_write_test": {
            "status": "UNSAFE_TO_CREATE_TEST_KEA_SUBNET",
            "reason": "No isolated non-production DHCP interface/subnet is configured for schema write lifecycle testing. LAN is production management path.",
        },
    }


def _apply_dhcp_server(config, api, plan, logger):
    deconflicted_ranges = []
    for item in plan.get("dnsmasq_cleanup", []):
        logger.info("module_09 removing overlapping dnsmasq range uuid=%s range=%s", item["uuid"], item["range"])
        api.post(DNSMASQ_DEL_RANGE_ENDPOINT + "/" + item["uuid"], {})
        deconflicted_ranges.append(item)
    if deconflicted_ranges:
        logger.info("module_09 reconfiguring dnsmasq after range cleanup")
        api.post(DNSMASQ_RECONFIGURE_ENDPOINT, {})

    logger.info("module_09 configuring kea dhcpv4 general settings")
    api.post(KEA_SET_ENDPOINT, plan["payloads"]["set_general"])

    subnet_created = False
    if not plan["current_state"]["matching_subnet_uuid"]:
        logger.info("module_09 provisioning kea lan subnet %s", plan["desired_state"]["subnet"])
        add_res = api.post(KEA_ADD_SUBNET_ENDPOINT, plan["payloads"]["add_subnet"])
        subnet_created = True

    logger.info("module_09 reconfiguring kea service")
    api.post(KEA_RECONFIGURE_ENDPOINT, {})

    kea_status = api.get(KEA_SERVICE_STATUS_ENDPOINT)
    return {
        "changed": bool(deconflicted_ranges or subnet_created or plan["changes"]),
        "deconflicted_dnsmasq_ranges": deconflicted_ranges,
        "subnet_created": subnet_created,
        "kea_status": kea_status,
    }


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for DHCP discovery.")
    api = require_api(context)
    kea_payload = api.get(KEA_GET_ENDPOINT)
    subnet_template = api.get(KEA_GET_SUBNET_ENDPOINT)
    subnet_payload = api.get(KEA_SEARCH_SUBNET_ENDPOINT)
    try:
        dnsmasq_payload = api.get(DNSMASQ_GET_ENDPOINT)
    except Exception as exc:
        logger.warning("dnsmasq_probe_failed module=%s error=%s", MODULE_NAME, exc)
        dnsmasq_payload = {}
    plan = build_dhcp_server_plan(config, kea_payload, subnet_payload, subnet_template, dnsmasq_payload)
    context.validation_results[MODULE_NAME] = plan

    endpoints = [
        verified_endpoint_note(KEA_GET_ENDPOINT),
        verified_endpoint_note(KEA_GET_SUBNET_ENDPOINT),
        verified_endpoint_note(KEA_SEARCH_SUBNET_ENDPOINT),
        verified_endpoint_note(DNSMASQ_GET_ENDPOINT),
        verified_endpoint_note(DNSMASQ_DEL_RANGE_ENDPOINT),
        verified_endpoint_note(KEA_SET_ENDPOINT),
        verified_endpoint_note(KEA_ADD_SUBNET_ENDPOINT),
    ]

    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else "DRY_RUN" if config.dry_run or config.api.read_only else plan["status"]
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(MODULE_NAME, status, False, "DHCP server plan generated; no writes performed.", {"plan": redact(plan), "verified_endpoints": endpoints})

    if plan["status"] == "NO_OP":
        return ModuleResult(MODULE_NAME, "PASS", False, "DHCP server is already correctly configured on Kea.", {"plan": redact(plan), "verified_endpoints": endpoints})

    try:
        result = _apply_dhcp_server(config, api, plan, logger)
    except Exception as exc:
        logger.error("dhcp_server_write_failed module=%s error=%s", MODULE_NAME, exc)
        return ModuleResult(MODULE_NAME, "FAIL", False, "DHCP server write failed: " + str(exc), {"plan": redact(plan)})

    return ModuleResult(MODULE_NAME, "PASS", result["changed"], "DHCP server configured and standardized on Kea.", {"result": redact(result), "verified_endpoints": endpoints})


if __name__ == "__main__":
    print(run())

