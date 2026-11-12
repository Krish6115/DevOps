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

MODULE_NAME = "14_watchdog"
MONIT_GET_ENDPOINT = "/api/monit/settings/get"
MONIT_SEARCH_SERVICE_ENDPOINT = "/api/monit/settings/searchService"
MONIT_GET_SERVICE_ENDPOINT = "/api/monit/settings/getService"
MONIT_ADD_SERVICE_ENDPOINT = "/api/monit/settings/addService"
MONIT_SET_SERVICE_ENDPOINT = "/api/monit/settings/setService"
MONIT_DEL_SERVICE_ENDPOINT = "/api/monit/settings/delService"
MONIT_SET_ENDPOINT = "/api/monit/settings/set"
MONIT_STATUS_ENDPOINT = "/api/monit/service/status"
MONIT_RECONFIGURE_ENDPOINT = "/api/monit/service/reconfigure"

KNOWN_SERVICE_SPECS = {
    "radiusd": {
        "name": "radiusd",
        "description": "FreeRADIUS Server",
        "type": "process",
        "pidfile": "/var/run/radiusd/radiusd.pid",
        "match": "radiusd",
        "start": "/usr/local/etc/rc.d/radiusd start",
        "stop": "/usr/local/etc/rc.d/radiusd stop",
    },
    "unbound": {
        "name": "unbound",
        "description": "DNS Resolver",
        "type": "process",
        "pidfile": "/var/run/unbound.pid",
        "match": "unbound",
        "start": "/usr/local/sbin/pluginctl -s unbound start",
        "stop": "/usr/local/sbin/pluginctl -s unbound stop",
    },
    "ntpd": {
        "name": "ntpd",
        "description": "NTP clock sync",
        "type": "process",
        "pidfile": "/var/run/ntpd.pid",
        "match": "ntpd",
        "start": "/usr/sbin/service ntpd start",
        "stop": "/usr/sbin/service ntpd stop",
    },
    "syslogd": {
        "name": "syslogd",
        "description": "System Logger Daemon",
        "type": "process",
        "pidfile": "/var/run/syslog.pid",
        "match": "syslogd",
        "start": "/usr/sbin/service syslogd start",
        "stop": "/usr/sbin/service syslogd stop",
    },
    "dhcpd": {
        "name": "dhcpd",
        "description": "Kea DHCPv4 Service",
        "type": "process",
        "pidfile": "/var/run/kea/kea-dhcp4.kea-dhcp4.pid",
        "match": "kea-dhcp4",
        "start": "/usr/local/sbin/pluginctl -s kea start",
        "stop": "/usr/local/sbin/pluginctl -s kea stop",
    },
    "dpinger": {
        "name": "dpinger",
        "description": "Gateway Monitoring Daemon",
        "type": "process",
        "pidfile": "",
        "match": "dpinger",
        "start": "",
        "stop": "",
    },
    "sshd": {
        "name": "sshd",
        "description": "Secure Shell Daemon",
        "type": "process",
        "pidfile": "/var/run/sshd.pid",
        "match": "sshd",
        "start": "/usr/sbin/service sshd start",
        "stop": "/usr/sbin/service sshd stop",
    },
    "dnsbl": {
        "name": "dnsbl",
        "not_applicable": True,
        "reason": "pfBlockerNG is pfSense-specific; DNSBL is handled natively by Unbound on OPNsense without a standalone daemon.",
    },
}


def _desired_services(fetcher=None):
    fetcher = fetcher or DataFetcher()
    services = []
    seen = set()
    for row in fetcher.fetch("watchdogservices"):
        sno = row[0].strip() if len(row) > 0 else ""
        raw_name = row[1].strip() if len(row) > 1 else ""
        if not sno or not raw_name:
            continue
        service_key = raw_name.split(":")[0].strip().lower()
        if service_key in seen:
            continue
        seen.add(service_key)
        spec = KNOWN_SERVICE_SPECS.get(service_key, {})
        services.append({
            "sno": sno,
            "raw_name": raw_name,
            "name": spec.get("name", service_key),
            "service_key": service_key,
            "description": spec.get("description", raw_name),
            "type": spec.get("type", "process"),
            "pidfile": spec.get("pidfile", ""),
            "match": spec.get("match", ""),
            "start": spec.get("start", ""),
            "stop": spec.get("stop", ""),
            "not_applicable": spec.get("not_applicable", False),
            "reason": spec.get("reason", ""),
        })
    return services


def _current_services(monit_payload):
    current = {}
    if not isinstance(monit_payload, dict):
        return current
    if "rows" in monit_payload and isinstance(monit_payload["rows"], list):
        for row in monit_payload["rows"]:
            name = str(row.get("name", "")).strip().lower()
            if name:
                current[name] = row
    monit_data = monit_payload.get("monit", {})
    if isinstance(monit_data, dict):
        svc_data = monit_data.get("service", {})
        if isinstance(svc_data, dict):
            for uuid, item in svc_data.items():
                if isinstance(item, dict):
                    name = str(item.get("name", "")).strip().lower()
                    if name:
                        row_copy = dict(item)
                        row_copy["uuid"] = uuid
                        current[name] = row_copy
        elif isinstance(svc_data, str) and svc_data.strip():
            current[svc_data.strip().lower()] = {"name": svc_data.strip()}
    return current


def _payload_for(item):
    return {
        "service": {
            "enabled": "1",
            "name": item["name"],
            "description": item.get("description", ""),
            "type": item.get("type", "process"),
            "pidfile": item.get("pidfile", ""),
            "match": item.get("match", ""),
            "path": "",
            "timeout": "300",
            "starttimeout": "30",
            "address": "",
            "interface": "",
            "start": item.get("start", ""),
            "stop": item.get("stop", ""),
            "tests": "",
            "depends": "",
            "polltime": "",
        }
    }


def build_watchdog_plan(config, monit_payload, status_payload=None, fetcher=None):
    desired = _desired_services(fetcher)
    current = _current_services(monit_payload)
    current_text = (str(monit_payload) + " " + str(status_payload or "")).lower()

    general = monit_payload.get("monit", {}).get("general", {}) if isinstance(monit_payload, dict) else {}
    monit_enabled = str(general.get("enabled", "0")) == "1"

    diff = []
    conflicts = []

    for item in desired:
        if item.get("not_applicable"):
            diff.append({
                "service": item["name"],
                "service_key": item["service_key"],
                "decision": "NOT_APPLICABLE",
                "reason": item.get("reason", ""),
            })
            continue

        existing = current.get(item["service_key"]) or (item["service_key"] in current_text)
        if existing:
            existing_row = current.get(item["service_key"], {})
            diff.append({
                "service": item["name"],
                "service_key": item["service_key"],
                "decision": "NO_OP",
                "uuid": existing_row.get("uuid", ""),
                "current": existing_row,
            })
        else:
            diff.append({
                "service": item["name"],
                "service_key": item["service_key"],
                "decision": "CREATE",
                "payload": _payload_for(item),
            })

    if not isinstance(monit_payload, dict) or "monit" not in monit_payload:
        conflicts.append({"type": "missing_monit_schema", "message": "Monit settings schema was not returned."})

    decisions = [d["decision"] for d in diff]
    if conflicts:
        status = "BLOCKED_SCHEMA"
    elif not diff or all(d in ("NO_OP", "NOT_APPLICABLE") for d in decisions):
        status = "NO_OP"
    else:
        status = "DRY_RUN_READY"

    return {
        "status": status,
        "pfSense_intent": "Add selected services to Service Watchdog and enable notifications.",
        "opnsense_equivalent": "Monit service monitoring configuration.",
        "desired_services": desired,
        "monit_enabled": monit_enabled,
        "diff": diff,
        "conflicts": conflicts,
        "api_paths": {
            "get": MONIT_GET_ENDPOINT,
            "search_service": MONIT_SEARCH_SERVICE_ENDPOINT,
            "get_service": MONIT_GET_SERVICE_ENDPOINT + "/{uuid}",
            "add_service": MONIT_ADD_SERVICE_ENDPOINT,
            "set_service": MONIT_SET_SERVICE_ENDPOINT + "/{uuid}",
            "del_service": MONIT_DEL_SERVICE_ENDPOINT + "/{uuid}",
            "set_general": MONIT_SET_ENDPOINT,
            "reconfigure": MONIT_RECONFIGURE_ENDPOINT,
            "status": MONIT_STATUS_ENDPOINT,
        },
        "rollback_plan": "delete newly created Monit services by UUID and restore general settings",
    }


def _approval_gate(config, conflicts):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not config.module_approvals.watchdog_approved:
        reasons.append("watchdog_approved is false")
    if conflicts:
        reasons.append("plan has conflicts")
    return {"allowed": not reasons, "reasons": reasons}


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for Watchdog/Monit discovery.")
    api = require_api(context)

    try:
        monit_payload = api.get(MONIT_GET_ENDPOINT)
        status_payload = api.get(MONIT_STATUS_ENDPOINT)
    except Exception as exc:
        return ModuleResult(MODULE_NAME, "BLOCKED_DEPENDENCY", False, "Monit API is not available for Watchdog automation.", {"error": str(exc)})

    plan = build_watchdog_plan(config, monit_payload, status_payload)
    plan["approval_gate"] = _approval_gate(config, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan

    if not plan["approval_gate"]["allowed"]:
        if plan["status"] == "NO_OP":
            status = "PASS"
        elif plan["conflicts"]:
            status = "BLOCKED_SCHEMA"
        else:
            status = "DRY_RUN"
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(MODULE_NAME, status, False, "Watchdog/Monit plan generated; no writes performed.", {
            "plan": redact(plan),
            "verified_endpoints": [
                verified_endpoint_note(MONIT_GET_ENDPOINT),
                verified_endpoint_note(MONIT_SEARCH_SERVICE_ENDPOINT),
                verified_endpoint_note(MONIT_STATUS_ENDPOINT),
            ],
        })

    # Gate open — production write
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "Monit watchdog configuration already matches desired state.", {"plan": redact(plan)})

    created = []
    try:
        # 1. Enable Monit in general settings if disabled
        general = monit_payload.get("monit", {}).get("general", {})
        if str(general.get("enabled", "0")) != "1":
            set_gen = api.post(MONIT_SET_ENDPOINT, {"monit": {"general": {"enabled": "1"}}})
            if set_gen.get("result") != "saved":
                raise RuntimeError(f"Failed to enable Monit in general settings: {set_gen}")
            logger.info("monit_general_enabled result=%s", set_gen)

        # 2. Add desired services
        for item in plan["diff"]:
            if item["decision"] == "CREATE":
                resp = api.post(MONIT_ADD_SERVICE_ENDPOINT, item["payload"])
                if resp.get("result") != "saved":
                    raise RuntimeError(f"Failed to create Monit service for {item['service']}: {resp}")
                uuid = resp.get("uuid", "")
                created.append({"name": item["service"], "service_key": item["service_key"], "uuid": uuid})
                logger.info("monit_service_created name=%s uuid=%s", item["service"], uuid)

        # 3. Reconfigure Monit service
        reconf = api.post(MONIT_RECONFIGURE_ENDPOINT, {})
        logger.info("monit_service_reconfigure result=%s", reconf)
        time.sleep(2)

        # 4. Read-back verification
        after_monit = api.get(MONIT_GET_ENDPOINT)
        after_status = api.get(MONIT_STATUS_ENDPOINT)
        after_plan = build_watchdog_plan(config, after_monit, after_status)

        changed = bool(created)
        if after_plan["status"] == "NO_OP" or all(i["decision"] in ("NO_OP", "NOT_APPLICABLE") for i in after_plan["diff"]):
            logger.info("module_complete module=%s status=PASS changed=%s created=%s", MODULE_NAME, changed, len(created))
            return ModuleResult(
                MODULE_NAME,
                "PASS",
                changed,
                f"Monit watchdog configuration written and verified. Created: {len(created)} services.",
                {"created_count": len(created), "after_plan_status": after_plan["status"]},
            )
        logger.error("module_verify_failed module=%s after_plan=%s", MODULE_NAME, redact(after_plan))
        return ModuleResult(MODULE_NAME, "FAIL", changed, "Monit watchdog write completed but read-back verification failed.", {"created": len(created), "after_plan": redact(after_plan)})

    except Exception as exc:
        logger.error("module_write_failed module=%s error=%s", MODULE_NAME, exc)
        rollback = []
        for entry in created:
            uuid = entry.get("uuid")
            if uuid:
                try:
                    del_res = api.post(f"{MONIT_DEL_SERVICE_ENDPOINT}/{uuid}", {})
                    rollback.append({"name": entry["name"], "uuid": uuid, "status": "deleted"})
                except Exception as rb_exc:
                    rollback.append({"name": entry["name"], "uuid": uuid, "status": "failed", "error": str(rb_exc)})
        if rollback:
            try:
                api.post(MONIT_RECONFIGURE_ENDPOINT, {})
            except Exception:
                pass
        return ModuleResult(MODULE_NAME, "FAIL", bool(created), f"Monit watchdog write failed: {exc}", {"rollback": rollback, "created": len(created)})


if __name__ == "__main__":
    print(run())
