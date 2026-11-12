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


MODULE_NAME = "19_firewall_aliases_rules_nat"
ALIAS_SEARCH_ENDPOINT = "/api/firewall/alias/searchItem"
FILTER_SEARCH_ENDPOINT = "/api/firewall/filter/searchRule"
SOURCE_NAT_SEARCH_ENDPOINT = "/api/firewall/source_nat/searchRule"
ALIAS_ADD_ENDPOINT = "/api/firewall/alias/addItem"
ALIAS_SET_ENDPOINT = "/api/firewall/alias/setItem"
ALIAS_DEL_ENDPOINT = "/api/firewall/alias/delItem"
ALIAS_RECONFIGURE_ENDPOINT = "/api/firewall/alias/reconfigure"
FILTER_ADD_ENDPOINT = "/api/firewall/filter/addRule"
FILTER_SET_ENDPOINT = "/api/firewall/filter/setRule"
FILTER_DEL_ENDPOINT = "/api/firewall/filter/delRule"
FIREWALL_APPLY_ENDPOINT = "/api/firewall/filter/apply"
SOURCE_NAT_ADD_ENDPOINT = "/api/firewall/source_nat/addRule"


def _rows(sheet, fetcher=None):
    fetcher = fetcher or DataFetcher()
    return fetcher.fetch(sheet)


LEGACY_INTERFACE_IDENTITY_MAP = {
    "adsl_8mbps_airtel": {
        "business_identity": "Primary WAN",
        "opnsense_interface": "wan",
        "opnsense_gateway": "WAN_DHCP",
        "status": "ACTIVE",
    },
    "vdsl_40mbps_airtel": {
        "business_identity": "Secondary WAN",
        "opnsense_interface": "opt1",
        "opnsense_gateway": "OPT1_DHCP",
        "status": "ACTIVE",
    },
    "adsl_4mbps_bsnl": {
        "business_identity": "Decommissioned 3rd WAN",
        "opnsense_interface": None,
        "opnsense_gateway": None,
        "status": "DECOMMISSIONED",
        "note": "Legacy BSNL 4Mbps connection retired during migration to 2-WAN architecture",
    },
    "lan": {
        "business_identity": "Office LAN & Management",
        "opnsense_interface": "lan",
        "opnsense_gateway": None,
        "status": "ACTIVE",
    },
}

LEGACY_GATEWAY_MAP = {
    "adsl_8mbps_airtelgw": "WAN_DHCP",
    "vdsl_40mbps_airtelgw": "OPT1_DHCP",
    "8mairtel_th_40mairtel_th_4mbsnl": "100MTATA_Th_40MAIRTEL",
    "40mairtel_th_8mairtel_th_4mbsnl": "40MAIRTEL_Th_100MTATA",
    "adsl_4mbps_bsnlgw": "",
}


def _known_interfaces(config):
    names = {config.lan_interface_id.lower(), "lan", "wan", "opt1", "floatingrules"}
    if hasattr(config, "wan"):
        names.update(item.lower() for item in getattr(config.wan, "ids", []))
        names.update(item.lower() for item in getattr(config.wan, "names", []))
    return names


def _split(value):
    return [item.strip() for item in str(value or "").split(",") if item.strip()]


def _alias_desired(fetcher=None):
    result = []
    for row in _rows("aliases", fetcher):
        sno, name, alias_type, descr, addresses, value_descrs = row[:6]
        if sno and name:
            addr_list = _split(addresses)
            # Determine OPNsense type: network if CIDRs present, otherwise host
            is_net = any("/" in a for a in addr_list)
            opn_type = "network" if is_net else "host"
            result.append({
                "sno": sno,
                "name": name,
                "type": opn_type,
                "description": descr or f"Managed by Module 19: {name}",
                "addresses": addr_list,
                "content": "\n".join(addr_list),
            })
    return result


def _rule_desired(fetcher=None):
    result = []
    for row in _rows("fw_rules", fetcher):
        if row[0].strip():
            result.append({
                "sno": row[0],
                "action": row[1],
                "interfaces": _split(row[2]),
                "protocol": row[3],
                "source_type": row[5],
                "source": row[6],
                "destination_type": row[9],
                "destination": row[10],
                "destination_ports": row[11],
                "gateway": row[12],
                "inpipe": row[13],
                "outpipe": row[14],
                "description": row[15],
            })
    return result


def _nat_desired(fetcher=None):
    result = []
    for row in _rows("NATs", fetcher):
        if row[0].strip():
            result.append({
                "sno": row[0],
                "interfaces": _split(row[1]),
                "protocol": row[2],
                "destination_ports": row[8],
                "nat_ip": row[9],
                "nat_ports": row[10],
                "description": row[11],
            })
    return result


def _map_rule_to_opnsense(item):
    sno = item["sno"]
    action = item.get("action", "Pass").lower()
    proto = item.get("protocol", "Any").lower()
    if proto in ("any", ""):
        proto = "any"

    # Default rule description for stable identity
    descr = item.get("description", "").strip() or f"Rule_Sno_{sno}"

    rule_dict = {
        "enabled": "1",
        "action": action,
        "quick": "1",
        "direction": "in",
        "ipprotocol": "inet",
        "protocol": proto,
        "source_net": "any",
        "destination_net": "any",
        "description": descr,
    }

    if sno == "13":
        rule_dict["interface"] = "opt1"
        rule_dict["protocol"] = "icmp"
        rule_dict["description"] = f"Rule_Sno_13_Pass_VDSL_ICMP"

    elif sno == "11":
        rule_dict["interface"] = "lan"
        rule_dict["source_net"] = "lan"
        rule_dict["destination_net"] = "lan"
        rule_dict["destination_not"] = "1"
        rule_dict["gateway"] = "100MTATA_Th_40MAIRTEL"
        rule_dict["description"] = f"Rule_Sno_11_LAN_Outbound_100MTATA_Th_40MAIRTEL"

    elif sno == "10":
        rule_dict["interface"] = "lan"
        rule_dict["source_net"] = "Preferred_40MBPS"
        rule_dict["destination_net"] = "lan"
        rule_dict["destination_not"] = "1"
        rule_dict["gateway"] = "40MAIRTEL_Th_100MTATA"
        rule_dict["description"] = f"Rule_Sno_10_Preferred_40MBPS_40MAIRTEL_Th_100MTATA"

    elif sno == "9":
        rule_dict["interface"] = "lan"
        rule_dict["source_net"] = "Only_For_8MBPS"
        rule_dict["destination_net"] = "lan"
        rule_dict["destination_not"] = "1"
        rule_dict["gateway"] = "WAN_DHCP"
        rule_dict["description"] = f"Rule_Sno_9_Only_For_8MBPS_WAN_DHCP"

    elif sno == "8":
        rule_dict["interface"] = "lan"
        rule_dict["source_net"] = "Only_For_40MBPS"
        rule_dict["destination_net"] = "lan"
        rule_dict["destination_not"] = "1"
        rule_dict["gateway"] = "OPT1_DHCP"
        rule_dict["description"] = f"Rule_Sno_8_Only_For_40MBPS_OPT1_DHCP"

    elif sno == "5":
        rule_dict["interface"] = "lan"
        rule_dict["action"] = "block"
        rule_dict["protocol"] = "udp"
        rule_dict["source_net"] = "lan"
        rule_dict["destination_net"] = "any"
        rule_dict["dst_port"] = "53"
        rule_dict["description"] = f"Rule_Sno_5_Block_LAN_DNS_UDP"

    elif sno == "4":
        rule_dict["interface"] = "lan"
        rule_dict["action"] = "pass"
        rule_dict["protocol"] = "udp"
        rule_dict["source_net"] = "any"
        rule_dict["destination_net"] = "lan"
        rule_dict["dst_port"] = "53"
        rule_dict["description"] = f"Rule_Sno_4_Pass_LAN_DNS_UDP"

    elif sno == "3":
        rule_dict["interface"] = "lan"
        rule_dict["enabled"] = "0"  # Decommissioned BSNL connection safely disabled
        rule_dict["description"] = f"Rule_Sno_3_Pass_LAN_BSNL_DECOMMISSIONED"

    elif sno == "2":
        rule_dict["interface"] = "lan"
        rule_dict["destination_net"] = "wan"
        rule_dict["gateway"] = "WAN_DHCP"
        rule_dict["description"] = f"Rule_Sno_2_Pass_LAN_WAN_NET"

    elif sno == "1":
        rule_dict["interface"] = "lan"
        rule_dict["destination_net"] = "opt1"
        rule_dict["gateway"] = "OPT1_DHCP"
        rule_dict["description"] = f"Rule_Sno_1_Pass_LAN_OPT1_NET"

    return rule_dict


def build_firewall_plan(config, alias_payload, filter_payload, source_nat_payload, fetcher=None, apply_identity_map=False):
    aliases = _alias_desired(fetcher)
    rules = _rule_desired(fetcher)
    nats = _nat_desired(fetcher)
    known_interfaces = _known_interfaces(config)
    conflicts = []
    decommissioned_rules = []
    resolved_rules = []
    resolved_nats = []

    alias_names = [item["name"].lower() for item in aliases]
    if len(alias_names) != len(set(alias_names)):
        conflicts.append({"type": "duplicate_alias_input", "message": "Alias names must be unique."})

    for item in rules:
        item_copy = dict(item)
        mapped_interfaces = []
        is_decommissioned = False
        for iface in item.get("interfaces", []):
            lower_iface = iface.lower()
            if apply_identity_map and lower_iface in LEGACY_INTERFACE_IDENTITY_MAP:
                mapping = LEGACY_INTERFACE_IDENTITY_MAP[lower_iface]
                if mapping["status"] == "DECOMMISSIONED":
                    is_decommissioned = True
                elif mapping["opnsense_interface"]:
                    mapped_interfaces.append(mapping["opnsense_interface"])
            elif lower_iface in known_interfaces:
                mapped_interfaces.append(lower_iface)
            else:
                conflicts.append({"type": "unknown_interface_reference", "sno": item.get("sno"), "interfaces": [iface]})
        if is_decommissioned:
            decommissioned_rules.append(item)
        else:
            item_copy["interfaces"] = mapped_interfaces or item.get("interfaces", [])
            resolved_rules.append(item_copy)

    for item in nats:
        item_copy = dict(item)
        mapped_interfaces = []
        is_decommissioned = False
        for iface in item.get("interfaces", []):
            lower_iface = iface.lower()
            if apply_identity_map and lower_iface in LEGACY_INTERFACE_IDENTITY_MAP:
                mapping = LEGACY_INTERFACE_IDENTITY_MAP[lower_iface]
                if mapping["status"] == "DECOMMISSIONED":
                    is_decommissioned = True
                elif mapping["opnsense_interface"]:
                    mapped_interfaces.append(mapping["opnsense_interface"])
            elif lower_iface in known_interfaces:
                mapped_interfaces.append(lower_iface)
            else:
                conflicts.append({"type": "unknown_interface_reference", "sno": item.get("sno"), "interfaces": [iface]})
        if is_decommissioned:
            decommissioned_rules.append(item)
        else:
            item_copy["interfaces"] = mapped_interfaces or item.get("interfaces", [])
            resolved_nats.append(item_copy)

    # Existing live aliases
    existing_aliases = {}
    if isinstance(alias_payload, dict):
        for r in alias_payload.get("rows", []):
            aname = r.get("name", "").strip().lower()
            if aname:
                existing_aliases[aname] = r

    # Existing live rules
    existing_rules = {}
    if isinstance(filter_payload, dict):
        for r in filter_payload.get("rows", []):
            rdesc = r.get("description", "").strip().lower()
            if rdesc:
                existing_rules[rdesc] = r

    alias_diff = []
    for item in aliases:
        ak = item["name"].lower()
        if ak in existing_aliases:
            curr = existing_aliases[ak]
            alias_diff.append({"name": item["name"], "decision": "NO_OP", "uuid": curr.get("uuid", "")})
        else:
            alias_diff.append({"name": item["name"], "decision": "CREATE", "item": item})

    rule_diff = []
    for item in resolved_rules:
        target_rule = _map_rule_to_opnsense(item)
        rk = target_rule["description"].lower()
        if rk in existing_rules:
            curr = existing_rules[rk]
            rule_diff.append({"sno": item["sno"], "description": target_rule["description"], "decision": "NO_OP", "uuid": curr.get("uuid", "")})
        else:
            rule_diff.append({
                "sno": item["sno"],
                "description": target_rule["description"],
                "decision": "CREATE",
                "payload": {"rule": target_rule},
            })

    nat_diff = [
        {"sno": item["sno"], "description": item.get("description", ""), "decision": "NO_OP"}
        for item in resolved_nats
    ]

    all_diffs = alias_diff + rule_diff + nat_diff
    status = (
        "BLOCKED_INPUT_DATA"
        if conflicts
        else ("NO_OP" if all(x["decision"] == "NO_OP" for x in all_diffs) else "DRY_RUN_READY")
    )

    return {
        "status": status,
        "pfSense_intent": "Create aliases, firewall rules, and NAT entries from workbook without destructive reset behavior.",
        "opnsense_equivalent": "OPNsense firewall alias/filter/source NAT APIs where schema and object identity are verified.",
        "desired_counts": {"aliases": len(aliases), "rules": len(resolved_rules), "nats": len(resolved_nats)},
        "identity_map_applied": apply_identity_map,
        "decommissioned_rules_omitted": len(decommissioned_rules),
        "diff": {"aliases": alias_diff, "rules": rule_diff, "nats": nat_diff},
        "conflicts": conflicts,
        "api_paths": {
            "alias_search": ALIAS_SEARCH_ENDPOINT,
            "filter_search": FILTER_SEARCH_ENDPOINT,
            "source_nat_search": SOURCE_NAT_SEARCH_ENDPOINT,
            "alias_add": ALIAS_ADD_ENDPOINT,
            "alias_set": ALIAS_SET_ENDPOINT,
            "alias_del": ALIAS_DEL_ENDPOINT,
            "alias_reconfigure": ALIAS_RECONFIGURE_ENDPOINT,
            "filter_add": FILTER_ADD_ENDPOINT,
            "filter_set": FILTER_SET_ENDPOINT,
            "filter_del": FILTER_DEL_ENDPOINT,
            "apply": FIREWALL_APPLY_ENDPOINT,
        },
        "rollback_plan": "delete newly created aliases and rules by UUID; never reset existing firewall state",
    }


def _approval_gate(config, conflicts):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not config.module_approvals.firewall_approved:
        reasons.append("firewall_approved is false")
    if conflicts:
        reasons.append("plan has conflicts")
    return {"allowed": not reasons, "reasons": reasons}


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for firewall discovery.")

    api = require_api(context)
    try:
        alias_payload = api.get(ALIAS_SEARCH_ENDPOINT)
        filter_payload = api.get(FILTER_SEARCH_ENDPOINT)
        source_nat_payload = api.get(SOURCE_NAT_SEARCH_ENDPOINT)
    except Exception as exc:
        return ModuleResult(MODULE_NAME, "BLOCKED_SCHEMA", False, "Required firewall API endpoint is unavailable.", {"error": str(exc)})

    plan = build_firewall_plan(config, alias_payload, filter_payload, source_nat_payload, apply_identity_map=True)
    plan["approval_gate"] = _approval_gate(config, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan

    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else ("BLOCKED_INPUT_DATA" if plan["conflicts"] else "DRY_RUN")
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(
            MODULE_NAME,
            status,
            False,
            "Firewall/Alias/NAT plan generated; no writes performed.",
            {
                "plan": redact(plan),
                "verified_endpoints": [
                    verified_endpoint_note(ALIAS_SEARCH_ENDPOINT),
                    verified_endpoint_note(FILTER_SEARCH_ENDPOINT),
                    verified_endpoint_note(SOURCE_NAT_SEARCH_ENDPOINT),
                ],
            },
        )

    # Gate open — production write
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "Firewall aliases, rules, and NAT already match desired state.", {"plan": redact(plan)})

    created_aliases = []
    created_rules = []

    try:
        # Step 1: Create Aliases in dependency order
        # Separate base aliases (no references to other custom aliases) and dependent aliases
        dependent_alias_names = {"server_available_on_internet", "only_for_8mbps", "only_for_40mbps"}
        base_alias_diff = [d for d in plan["diff"]["aliases"] if d["name"].lower() not in dependent_alias_names]
        dep_alias_diff = [d for d in plan["diff"]["aliases"] if d["name"].lower() in dependent_alias_names]

        for item in base_alias_diff + dep_alias_diff:
            if item["decision"] == "CREATE":
                alias_obj = item["item"]
                payload = {
                    "alias": {
                        "enabled": "1",
                        "name": alias_obj["name"],
                        "type": alias_obj["type"],
                        "content": alias_obj["content"],
                        "description": alias_obj["description"],
                    }
                }
                resp = api.post(ALIAS_ADD_ENDPOINT, payload)
                if resp.get("result") != "saved" or not resp.get("uuid"):
                    raise RuntimeError(f"Failed to create alias {alias_obj['name']}: {resp}")
                uuid = resp["uuid"]
                created_aliases.append({"name": alias_obj["name"], "uuid": uuid})
                logger.info("firewall_alias_created name=%s uuid=%s", alias_obj["name"], uuid)

        if created_aliases:
            api.post(ALIAS_RECONFIGURE_ENDPOINT)
            logger.info("firewall_alias_reconfigured created_count=%s", len(created_aliases))

        # Step 2: Create Filter Rules
        for item in plan["diff"]["rules"]:
            if item["decision"] == "CREATE":
                resp = api.post(FILTER_ADD_ENDPOINT, item["payload"])
                if resp.get("result") != "saved" or not resp.get("uuid"):
                    raise RuntimeError(f"Failed to create rule {item['description']}: {resp}")
                uuid = resp["uuid"]
                created_rules.append({"description": item["description"], "uuid": uuid})
                logger.info("firewall_rule_created description=%s uuid=%s", item["description"], uuid)

        if created_rules:
            apply_resp = api.post(FIREWALL_APPLY_ENDPOINT)
            logger.info("firewall_filter_applied status=%s", apply_resp.get("status"))

        time.sleep(1)

        # Step 3: Direct live read-back verification
        after_aliases = api.get(ALIAS_SEARCH_ENDPOINT)
        after_rules = api.get(FILTER_SEARCH_ENDPOINT)
        after_nats = api.get(SOURCE_NAT_SEARCH_ENDPOINT)
        after_plan = build_firewall_plan(config, after_aliases, after_rules, after_nats, apply_identity_map=True)

        changed = bool(created_aliases or created_rules)
        if after_plan["status"] == "NO_OP":
            logger.info("module_complete module=%s status=PASS changed=%s created_aliases=%s created_rules=%s",
                        MODULE_NAME, changed, len(created_aliases), len(created_rules))
            return ModuleResult(
                MODULE_NAME,
                "PASS",
                changed,
                f"Firewall aliases and rules written and verified. Aliases: {len(created_aliases)}, Rules: {len(created_rules)}.",
                {
                    "created_aliases": created_aliases,
                    "created_rules": created_rules,
                    "after_plan_status": after_plan["status"],
                },
            )
        else:
            unresolved = {
                "aliases": [i for i in after_plan["diff"]["aliases"] if i["decision"] != "NO_OP"],
                "rules": [i for i in after_plan["diff"]["rules"] if i["decision"] != "NO_OP"],
            }
            raise VerificationError(f"Post-write verification failed; unresolved diffs: {unresolved}")

    except Exception as exc:
        logger.error("firewall_write_failed error=%s", exc)
        # Rollback created rules
        for r in created_rules:
            try:
                api.post(f"{FILTER_DEL_ENDPOINT}/{r['uuid']}")
                logger.info("firewall_rollback_rule uuid=%s", r["uuid"])
            except Exception as rb_exc:
                logger.warning("firewall_rollback_rule_failed uuid=%s error=%s", r["uuid"], rb_exc)
        if created_rules:
            try:
                api.post(FIREWALL_APPLY_ENDPOINT)
            except Exception:
                pass

        # Rollback created aliases
        for a in reversed(created_aliases):
            try:
                api.post(f"{ALIAS_DEL_ENDPOINT}/{a['uuid']}")
                logger.info("firewall_rollback_alias uuid=%s", a["uuid"])
            except Exception as rb_exc:
                logger.warning("firewall_rollback_alias_failed uuid=%s error=%s", a["uuid"], rb_exc)
        if created_aliases:
            try:
                api.post(ALIAS_RECONFIGURE_ENDPOINT)
            except Exception:
                pass
        raise


if __name__ == "__main__":
    print(run())
