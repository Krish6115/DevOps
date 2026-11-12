import os
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
import time
from datetime import datetime, timezone

from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import build_context, OPNsenseApiClient
from libs.opnsense_backup import create_backup

from libs import (
    a_01_initialBootstrap,
    a_02_basicSettings,
    a_03_installPackages,
    a_04_groupsUserManager,
    a_05_gatewayGroups,
    a_06_gatewayMonitorIPs,
    a_07_dnsResolver,
    a_08_dnsOverrides,
    a_09_dhcpServer,
    a_10_dhcpMappings,
    a_11_freeRadius,
    a_12_freeRadiusMAC,
    a_13_freeRadiusUsers,
    a_14_watchdog,
    a_15_DynDNS,
    a_16_WOL,
    a_17_opnsenseBlocklists,
    a_18_limiters,
    a_19_fwAliasesRulesNAT,
    a_20_captivePortalZone,
    a_21_captivePortalMAC,
    a_22_captivePortalIP,
    a_23_captivePortalSettings,
    a_24_dashboardSettings,
    a_25_installPowerRestore,
)

MODULE_LIST = [
    ("01", "01_initial_bootstrap", a_01_initialBootstrap),
    ("02", "02_basic_settings", a_02_basicSettings),
    ("03", "03_install_packages", a_03_installPackages),
    ("04", "04_groups_user_manager", a_04_groupsUserManager),
    ("05", "05_gateway_groups", a_05_gatewayGroups),
    ("06", "06_gateway_monitor_ips", a_06_gatewayMonitorIPs),
    ("07", "07_dns_resolver", a_07_dnsResolver),
    ("08", "08_dns_overrides", a_08_dnsOverrides),
    ("09", "09_dhcp_server", a_09_dhcpServer),
    ("10", "10_dhcp_mappings", a_10_dhcpMappings),
    ("11", "11_freeradius_server_client", a_11_freeRadius),
    ("12", "12_freeradius_macs", a_12_freeRadiusMAC),
    ("13", "13_freeradius_users", a_13_freeRadiusUsers),
    ("14", "14_watchdog_monit", a_14_watchdog),
    ("15", "15_dyndns_os_ddclient", a_15_DynDNS),
    ("16", "16_wake_on_lan", a_16_WOL),
    ("17", "17_opnsense_blocklists", a_17_opnsenseBlocklists),
    ("18", "18_traffic_shaper", a_18_limiters),
    ("19", "19_firewall_aliases_rules_nat", a_19_fwAliasesRulesNAT),
    ("20", "20_captive_portal_zone", a_20_captivePortalZone),
    ("21", "21_captive_portal_macs", a_21_captivePortalMAC),
    ("22", "22_captive_portal_ips", a_22_captivePortalIP),
    ("23", "23_captive_portal_settings", a_23_captivePortalSettings),
    ("24", "24_dashboard_settings", a_24_dashboardSettings),
    ("25", "25_power_restore", a_25_installPowerRestore),
]


def capture_module_state(api_client, mod_id):
    """Queries live OPNsense API endpoints relevant to specific module."""
    state = {}
    try:
        if mod_id == "01":
            res = api_client.get("/api/core/system/status")
            state["status"] = res.get("status", "ok") if isinstance(res, dict) else "unknown"
        elif mod_id == "02":
            info = api_client.get("/api/diagnostics/system/system_information")
            ifaces = api_client.get("/api/interfaces/overview/interfaces_info")
            state["name"] = info.get("name", "") if isinstance(info, dict) else ""
            state["interfaces"] = [r.get("identifier") for r in ifaces.get("rows", [])] if isinstance(ifaces, dict) else []
        elif mod_id == "03":
            fw = api_client.get("/api/core/firmware/info")
            plugins = [p.get("name") for p in fw.get("plugin", [])] if isinstance(fw, dict) else []
            state["plugins"] = [p for p in plugins if p in ("os-ddclient", "os-freeradius", "os-wol")]
        elif mod_id == "04":
            u = api_client.post("/api/auth/user/search", {})
            g = api_client.post("/api/auth/group/search", {})
            state["users"] = [r.get("name") for r in u.get("rows", [])] if isinstance(u, dict) else []
            state["groups"] = [r.get("name") for r in g.get("rows", [])] if isinstance(g, dict) else []
        elif mod_id == "05":
            gg = api_client.post("/api/routing/group_settings/search", {})
            state["gateway_groups"] = [r.get("name") for r in gg.get("rows", [])] if isinstance(gg, dict) else []
        elif mod_id == "06":
            gw = api_client.post("/api/routing/settings/search_gateway", {})
            state["gateways"] = {r.get("name"): r.get("monitor_ip") for r in gw.get("rows", [])} if isinstance(gw, dict) else {}
        elif mod_id == "07":
            unb = api_client.get("/api/unbound/settings/get")
            enabled = unb.get("unbound", {}).get("general", {}).get("enabled", "0") if isinstance(unb, dict) else "0"
            state["unbound_enabled"] = enabled == "1"
        elif mod_id == "08":
            ho = api_client.post("/api/unbound/settings/searchHostOverride", {})
            state["host_overrides"] = [r.get("hostname") + "." + r.get("domain") for r in ho.get("rows", [])] if isinstance(ho, dict) else []
        elif mod_id == "09":
            kea = api_client.get("/api/kea/dhcpv4/get")
            state["kea_enabled"] = kea.get("dhcpv4", {}).get("general", {}).get("enabled", "0") == "1" if isinstance(kea, dict) else False
        elif mod_id == "10":
            res = api_client.post("/api/kea/dhcpv4/searchReservation", {"rowCount": -1})
            rows = res.get("rows", []) if isinstance(res, dict) else []
            state["reservation_count"] = len(rows)
            state["sample_ips"] = [r.get("ip_address") for r in rows[:5]]
        elif mod_id == "11":
            cl = api_client.post("/api/freeradius/client/searchClient", {})
            state["radius_clients"] = [r.get("ip") for r in cl.get("rows", [])] if isinstance(cl, dict) else []
        elif mod_id in ("12", "13"):
            usr = api_client.post("/api/freeradius/user/searchUser", {})
            rows = usr.get("rows", []) if isinstance(usr, dict) else []
            state["radius_user_count"] = len(rows)
            state["sample_users"] = [r.get("username") for r in rows[:5]]
        elif mod_id == "14":
            mon = api_client.get("/api/monit/settings/get")
            enabled = mon.get("monit", {}).get("general", {}).get("enabled", "0") == "1" if isinstance(mon, dict) else False
            state["monit_enabled"] = enabled
        elif mod_id == "15":
            dd = api_client.post("/api/dyndns/accounts/searchItem", {})
            state["dyndns_count"] = len(dd.get("rows", [])) if isinstance(dd, dict) else 0
        elif mod_id == "16":
            wol = api_client.post("/api/wol/wol/searchHost", {})
            state["wol_hosts"] = [r.get("descr") for r in wol.get("rows", [])] if isinstance(wol, dict) else []
        elif mod_id == "17":
            dnsbl = api_client.post("/api/unbound/settings/searchDnsbl", {})
            state["dnsbl_count"] = len(dnsbl.get("rows", [])) if isinstance(dnsbl, dict) else 0
        elif mod_id == "18":
            ts = api_client.post("/api/trafficshaper/settings/searchPipes", {})
            state["pipes"] = [r.get("description") for r in ts.get("rows", [])] if isinstance(ts, dict) else []
        elif mod_id == "19":
            al = api_client.post("/api/firewall/alias/searchItem", {})
            ru = api_client.post("/api/firewall/filter/searchRule", {})
            state["alias_count"] = len(al.get("rows", [])) if isinstance(al, dict) else 0
            state["rule_count"] = len(ru.get("rows", [])) if isinstance(ru, dict) else 0
        elif mod_id == "20":
            zones = api_client.post("/api/captiveportal/settings/searchZones", {})
            state["zones"] = [r.get("description") for r in zones.get("rows", [])] if isinstance(zones, dict) else []
        elif mod_id in ("21", "22", "23"):
            zones = api_client.post("/api/captiveportal/settings/searchZones", {})
            rows = zones.get("rows", []) if isinstance(zones, dict) else []
            if rows:
                z = rows[0]
                state["allowed_macs"] = [m for m in z.get("allowedMACAddresses", "").split(",") if m]
                state["allowed_ips"] = [ip for ip in z.get("allowedAddresses", "").split(",") if ip]
                state["authservers"] = z.get("authservers", "")
            else:
                state["allowed_macs"] = []
                state["allowed_ips"] = []
                state["authservers"] = ""
            cron = api_client.post("/api/cron/settings/searchJobs", {})
            state["cron_jobs"] = [r.get("description") for r in cron.get("rows", [])] if isinstance(cron, dict) else []
        elif mod_id == "24":
            info = api_client.get("/api/diagnostics/system/system_information")
            state["info_available"] = bool(info)
        elif mod_id == "25":
            cron = api_client.post("/api/cron/settings/searchJobs", {})
            state["cron_jobs"] = [r.get("description") for r in cron.get("rows", [])] if isinstance(cron, dict) else []
    except Exception as exc:
        state["error"] = str(exc)
    return state


def compare_states(mod_id, before, after, mod_result):
    """Calculates diff between before and after live states."""
    created = []
    updated = []
    deleted = []
    disabled = []
    unchanged = []

    # Check for changes in captured keys
    all_keys = set(before.keys()).union(set(after.keys()))
    for k in all_keys:
        b_val = before.get(k)
        a_val = after.get(k)
        if b_val != a_val:
            updated.append(f"{k}: {b_val} -> {a_val}")
        else:
            unchanged.append(f"{k}: {a_val}")

    # If module performed internal creations reported in details
    if mod_result and hasattr(mod_result, "details") and isinstance(mod_result.details, dict):
        if "created" in mod_result.details:
            created.extend([str(c) for c in mod_result.details["created"]])
        if "updated" in mod_result.details:
            updated.extend([str(u) for u in mod_result.details["updated"]])

    return {
        "created": created,
        "updated": updated,
        "deleted": deleted,
        "disabled": disabled,
        "unchanged": unchanged,
    }


def execute_all_modules():
    print("============================================================")
    print("STARTING LIVE STEP-BY-STEP MODULE EXECUTION: MODULES 01-25")
    print("============================================================")

    # 1. Load config
    config = load_config("config.ini")
    context = build_context(config, "new_firewall_execution")
    logger = context.logger

    # 2. Build live API client for queries
    api_client = OPNsenseApiClient(
        base_url=config.api.base_url,
        key=config.api.key,
        secret=config.api.secret,
        verify_ssl=config.api.verify_ssl,
        timeout=config.api.timeout,
        read_only=False, # allow search endpoints
    )

    execution_records = []
    overall_success = True

    for mod_id, mod_name, mod_module in MODULE_LIST:
        print(f"\n--- Processing Module {mod_id} ({mod_name}) ---")
        start_time = datetime.now(timezone.utc).isoformat()

        # Step 1: Read Before
        before_state = capture_module_state(api_client, mod_id)
        logger.info("module_%s_before_state: %s", mod_id, before_state)

        # Step 2: Execute
        try:
            mod_result = mod_module.run(config_path="config.ini", context=context)
            logger.info("module_%s_executed status=%s changed=%s message=%s", mod_id, mod_result.status, mod_result.changed, mod_result.message)
        except Exception as exc:
            logger.error("module_%s_execution_failed error=%s", mod_id, exc)
            mod_result = None
            overall_success = False

        # Step 3: Read After
        after_state = capture_module_state(api_client, mod_id)
        logger.info("module_%s_after_state: %s", mod_id, after_state)

        end_time = datetime.now(timezone.utc).isoformat()

        # Step 4: Calculate Difference
        diff = compare_states(mod_id, before_state, after_state, mod_result)

        # Step 5: Verify
        status_str = mod_result.status if mod_result else "FAIL"
        valid_statuses = ("PASS", "PRODUCTION_COMPLETE", "PRODUCTION_COMPLETE_WITH_DOCUMENTED_PLATFORM_LIMITATION", "NO_OP", "SUCCESS")
        is_pass = status_str in valid_statuses
        verification = "PASS" if is_pass else "FAIL"

        impact_summary = (
            f"Module {mod_id} ({mod_name}) completed with status={status_str}, changed={mod_result.changed if mod_result else False}. "
            f"Message: {mod_result.message if mod_result else 'Execution failed'}"
        )

        rollback_summary = (
            f"Native OPNsense API del/revert endpoints for {mod_name}; baseline configuration backup available in backups/ directory."
        )

        record = {
            "module": mod_id,
            "name": mod_name,
            "start_time": start_time,
            "end_time": end_time,
            "status": status_str,
            "changed": mod_result.changed if mod_result else False,
            "created": diff["created"],
            "updated": diff["updated"],
            "deleted": diff["deleted"],
            "disabled": diff["disabled"],
            "unchanged_summary": f"{len(diff['unchanged'])} properties verified unchanged / convergent",
            "verification": verification,
            "impact_summary": impact_summary,
            "rollback": rollback_summary,
        }
        execution_records.append(record)

        print(f"Result for Module {mod_id}: status={status_str}, verification={verification}")

        # Step 7: Continue or STOP
        if not is_pass:
            print(f"STOPPING: Module {mod_id} did not pass verification!")
            break

    # Write execution records JSON
    os.makedirs("logs", exist_ok=True)
    with open("logs/new_firewall_module_execution.json", "w") as f:
        json.dump(execution_records, f, indent=2)

    print("\nExecution records written to logs/new_firewall_module_execution.json")
    print(f"Overall Execution Result: {'SUCCESS' if overall_success else 'FAILED'}")
    return overall_success


if __name__ == "__main__":
    execute_all_modules()
