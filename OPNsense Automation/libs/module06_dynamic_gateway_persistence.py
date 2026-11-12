from dataclasses import dataclass
from typing import Any, Dict, List

from libs.a_06_gatewayMonitorIPs import ROUTING_SEARCH_GATEWAY_ENDPOINT

DECISION_UNSAFE = "UNSAFE_TO_CREATE_TEST_GATEWAY"
DECISION_CANDIDATE_AVAILABLE = "ISOLATED_TEST_CANDIDATE_AVAILABLE"
PRODUCTION_GATEWAYS = {"WAN_DHCP", "OPT1_DHCP"}
PRODUCTION_GROUPS = {"100MTATA_Th_40MAIRTEL", "40MAIRTEL_Th_100MTATA"}
SYSTEM_ONLY_INTERFACES = {"lo0", "enc0", "pflog0", "pfsync0"}


@dataclass(frozen=True)
class DynamicGatewayPersistenceFeasibility:
    decision: str
    safe_candidates: List[Dict[str, Any]]
    production_gateways: List[Dict[str, Any]]
    production_groups: List[Dict[str, Any]]
    reasons: List[str]


def _rows(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    if not isinstance(payload, dict):
        return []
    return payload.get("rows", []) or []


def _is_assigned_interface(row: Dict[str, Any]) -> bool:
    return bool(str(row.get("identifier", "")).strip())


def _is_system_only(row: Dict[str, Any]) -> bool:
    device = str(row.get("device", "")).strip().lower()
    identifier = str(row.get("identifier", "")).strip().lower()
    return device in SYSTEM_ONLY_INTERFACES or identifier in SYSTEM_ONLY_INTERFACES


def _production_interface_ids(config) -> set:
    ids = {"wan", "lan", "opt1"}
    ids.update(str(item).lower() for item in getattr(config.wan, "ids", []))
    ids.add(str(config.lan_interface_id).lower())
    for rule in config.gateway_identities.values():
        ids.add(str(rule.interface).lower())
    return ids


def analyze_isolated_dhcp_gateway_feasibility(config, interfaces_payload: Dict[str, Any], gateways_payload: Dict[str, Any], groups_payload: Dict[str, Any]) -> DynamicGatewayPersistenceFeasibility:
    production_interfaces = _production_interface_ids(config)
    production_gateway_rows = [row for row in _rows(gateways_payload) if str(row.get("name")) in PRODUCTION_GATEWAYS]
    production_group_rows = [row for row in _rows(groups_payload) if str(row.get("name")) in PRODUCTION_GROUPS]
    safe_candidates = []
    reasons = []

    for row in _rows(interfaces_payload):
        identifier = str(row.get("identifier", "")).strip().lower()
        device = str(row.get("device", "")).strip()
        status = str(row.get("status", "")).strip().lower()
        if not _is_assigned_interface(row):
            reasons.append("Interface device " + device + " is unassigned; creating/assigning it would be a state change outside this experiment.")
            continue
        if _is_system_only(row):
            reasons.append("Interface " + (identifier or device) + " is system-only and not a valid isolated DHCP gateway test target.")
            continue
        if identifier in production_interfaces:
            reasons.append("Interface " + identifier + " is part of production topology and cannot be used for an isolated test.")
            continue
        if status != "up":
            reasons.append("Interface " + identifier + " is not up; DHCP gateway behavior cannot be validated safely.")
            continue
        interface_gateways = [gw for gw in _rows(gateways_payload) if str(gw.get("interface", "")).lower() == identifier and gw.get("dynamic") is True]
        if not interface_gateways:
            reasons.append("Interface " + identifier + " has no dynamic DHCP gateway to test.")
            continue
        safe_candidates.append({"interface": identifier, "device": device, "gateways": interface_gateways})

    if safe_candidates:
        return DynamicGatewayPersistenceFeasibility(DECISION_CANDIDATE_AVAILABLE, safe_candidates, production_gateway_rows, production_group_rows, reasons)
    if not production_gateway_rows:
        reasons.append("Production DHCP gateways were not found; experiment cannot establish safety baseline.")
    if len(production_group_rows) != len(PRODUCTION_GROUPS):
        reasons.append("Expected Module 05 production gateway groups were not both present; experiment cannot establish safety baseline.")
    reasons.append("No non-production assigned interface with a dynamic DHCP gateway exists.")
    return DynamicGatewayPersistenceFeasibility(DECISION_UNSAFE, [], production_gateway_rows, production_group_rows, reasons)


def run_read_only_feasibility_check(config, api):
    interfaces_payload = api.get("/api/interfaces/overview/interfaces_info")
    gateways_payload = api.get(ROUTING_SEARCH_GATEWAY_ENDPOINT)
    groups_payload = api.get("/api/routing/group_settings/search")
    return analyze_isolated_dhcp_gateway_feasibility(config, interfaces_payload, gateways_payload, groups_payload)
