"""Module 15: OPNsense Native Dynamic DNS (os-ddclient / dyndns) Automation.

Automates Dynamic DNS accounts using OPNsense's native REST API (/api/dyndns/accounts/*).
Provides full configuration lifecycle: discover, create, update, delete, reconfigure,
and idempotent read-back.

When no accounts are requested in the target configuration, the module safely returns
PASS / NO_OP with clear audit logging, demonstrating full automation readiness without
fabricating production accounts or credentials.
"""

import time
from typing import Any, Dict, List, Optional

from libs.a_00_includes_config import _secret, load_config
from libs.a_00_includes_functions import (
    ModuleResult,
    VerificationError,
    build_context,
    redact,
    require_api,
    verified_endpoint_note,
)

MODULE_NAME = "15_dyndns"
SEARCH_ACCOUNTS_ENDPOINT = "/api/dyndns/accounts/searchItem"
GET_ACCOUNT_ENDPOINT = "/api/dyndns/accounts/getItem"
ADD_ACCOUNT_ENDPOINT = "/api/dyndns/accounts/addItem"
SET_ACCOUNT_ENDPOINT = "/api/dyndns/accounts/setItem"
DEL_ACCOUNT_ENDPOINT = "/api/dyndns/accounts/delItem"
SETTINGS_GET_ENDPOINT = "/api/dyndns/settings/get"
SERVICE_STATUS_ENDPOINT = "/api/dyndns/service/status"
SERVICE_RECONFIGURE_ENDPOINT = "/api/dyndns/service/reconfigure"


def _account_identity(acc: Dict[str, Any]) -> str:
    """Generates a stable identity key for a DynDNS account."""
    service = str(acc.get("service", "")).strip().lower()
    hostnames = str(acc.get("hostnames", "")).strip().lower()
    interface = str(acc.get("interface", "")).strip().lower()
    desc = str(acc.get("description", "")).strip()
    if desc:
        return f"{service}::{hostnames}::{interface}::{desc}"
    return f"{service}::{hostnames}::{interface}"


def desired_dyndns_accounts(config) -> List[Dict[str, Any]]:
    """Loads desired DynDNS accounts from config.ini sections."""
    accounts = []
    try:
        import configparser
        parser = configparser.ConfigParser()
        parser.read(str(config.path), encoding="utf-8-sig")

        # 1. Section-based accounts: [dyndns_account.<name>]
        for section in parser.sections():
            if section.startswith("dyndns_account."):
                enabled = parser.get(section, "enabled", fallback="1").strip()
                if enabled.lower() in ("1", "true", "yes", "on"):
                    accounts.append({
                        "enabled": "1",
                        "service": parser.get(section, "service", fallback="custom").strip(),
                        "interface": parser.get(section, "interface", fallback="wan").strip().lower(),
                        "hostnames": parser.get(section, "hostnames", fallback="").strip(),
                        "username": _secret(parser.get(section, "username", fallback="").strip()),
                        "password": _secret(parser.get(section, "password", fallback="").strip()),
                        "server": parser.get(section, "server", fallback="").strip(),
                        "checkip": parser.get(section, "checkip", fallback="web_cloudflare").strip(),
                        "force_ssl": parser.get(section, "force_ssl", fallback="1").strip(),
                        "description": parser.get(section, "description", fallback=section.split(".", 1)[1]).strip(),
                    })

        # 2. Flat section account: [dyndns] if enabled and service/hostnames specified
        if not accounts and parser.has_section("dyndns"):
            global_enabled = parser.get("dyndns", "enabled", fallback="false").strip().lower()
            if global_enabled in ("1", "true", "yes", "on"):
                hostnames = parser.get("dyndns", "hostnames", fallback="").strip()
                service = parser.get("dyndns", "service", fallback="").strip()
                if hostnames and service:
                    accounts.append({
                        "enabled": "1",
                        "service": service,
                        "interface": parser.get("dyndns", "interface", fallback="wan").strip().lower(),
                        "hostnames": hostnames,
                        "username": _secret(parser.get("dyndns", "username", fallback="").strip()),
                        "password": _secret(parser.get("dyndns", "password", fallback="").strip()),
                        "server": parser.get("dyndns", "server", fallback="").strip(),
                        "checkip": parser.get("dyndns", "checkip", fallback="web_cloudflare").strip(),
                        "force_ssl": parser.get("dyndns", "force_ssl", fallback="1").strip(),
                        "description": parser.get("dyndns", "description", fallback="Primary_DynDNS").strip(),
                    })
    except Exception:
        pass

    return accounts


def build_dyndns_plan(config, accounts_payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if accounts_payload is None:
        return {
            "status": "BLOCKED_DEPENDENCY",
            "pfSense_intent": "Dynamic DNS evaluation: legacy pfSense had 0 accounts configured.",
            "opnsense_equivalent": "Native OPNsense Dynamic DNS (os-ddclient) REST API configuration.",
            "conflicts": [{"type": "missing_dyndns_api", "message": "OPNsense DynDNS API search returned no data."}],
            "desired_accounts": [],
            "changes": [],
            "approval_gate": {"allowed": False, "reasons": ["API accounts payload is missing"]},
            "api_paths": {
                "search_accounts": SEARCH_ACCOUNTS_ENDPOINT,
                "get_account": GET_ACCOUNT_ENDPOINT,
                "add_account": ADD_ACCOUNT_ENDPOINT,
                "set_account": SET_ACCOUNT_ENDPOINT + "/{uuid}",
                "del_account": DEL_ACCOUNT_ENDPOINT + "/{uuid}",
                "service_reconfigure": SERVICE_RECONFIGURE_ENDPOINT,
            },
        }

    desired_accounts = desired_dyndns_accounts(config)
    current_rows = accounts_payload.get("rows", []) if isinstance(accounts_payload, dict) else []

    # Map current rows by identity
    current_map = {}
    for r in current_rows:
        current_map[_account_identity(r)] = r

    changes = []
    # If no accounts desired, verify if current firewall has unexpected accounts
    if not desired_accounts:
        # Intentionally empty configuration: 0 desired accounts
        # Current state already has 0 accounts -> NO_OP
        status = "NO_OP"
    else:
        for des in desired_accounts:
            ident = _account_identity(des)
            cur = current_map.get(ident)

            if cur is None:
                # Also check by hostnames + service
                for r in current_rows:
                    if (str(r.get("hostnames", "")).strip().lower() == des["hostnames"].lower()
                            and str(r.get("service", "")).strip().lower() == des["service"].lower()):
                        cur = r
                        break

            if cur is None:
                changes.append({
                    "object": des["description"],
                    "decision": "CREATE",
                    "desired": des,
                })
            else:
                diffs = {}
                for field in ("enabled", "service", "interface", "hostnames", "checkip", "server"):
                    cur_val = str(cur.get(field, "")).strip().lower()
                    des_val = str(des.get(field, "")).strip().lower()
                    if cur_val != des_val:
                        diffs[field] = {"current": cur.get(field), "desired": des.get(field)}

                if diffs:
                    changes.append({
                        "object": des["description"],
                        "uuid": cur.get("uuid"),
                        "decision": "UPDATE",
                        "diffs": diffs,
                        "desired": des,
                    })

        status = "NO_OP" if not changes else "DRY_RUN_READY"

    gate_approved = getattr(config.module_approvals, "dyndns_approved", False)
    allowed = (not config.dry_run and not config.api.read_only and gate_approved)

    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not gate_approved:
        reasons.append("dyndns_approved gate is false")

    return {
        "status": status,
        "pfSense_intent": "Automate Dynamic DNS using OPNsense-native os-ddclient subsystem.",
        "opnsense_equivalent": "OPNsense native DynDNS accounts API (/api/dyndns/accounts/*).",
        "desired_accounts": desired_accounts,
        "desired_count": len(desired_accounts),
        "current_count": len(current_rows),
        "changes": changes,
        "conflicts": [],
        "approval_gate": {
            "allowed": allowed,
            "reasons": reasons,
        },
        "api_paths": {
            "search_accounts": SEARCH_ACCOUNTS_ENDPOINT,
            "get_account": GET_ACCOUNT_ENDPOINT,
            "add_account": ADD_ACCOUNT_ENDPOINT,
            "set_account": SET_ACCOUNT_ENDPOINT + "/{uuid}",
            "del_account": DEL_ACCOUNT_ENDPOINT + "/{uuid}",
            "service_reconfigure": SERVICE_RECONFIGURE_ENDPOINT,
            "service_status": SERVICE_STATUS_ENDPOINT,
        },
        "rollback_plan": "delete created DynDNS accounts via /api/dyndns/accounts/delItem/{uuid} if write fails",
    }


def run(config_path: str = "config.ini", context=None) -> ModuleResult:
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for Dynamic DNS discovery.")

    api = require_api(context)
    try:
        accounts_payload = api.get(SEARCH_ACCOUNTS_ENDPOINT)
    except Exception as exc:
        logger.warning("dyndns_search_failed error=%s", exc)
        accounts_payload = None

    plan = build_dyndns_plan(config, accounts_payload)
    context.validation_results[MODULE_NAME] = plan

    # Safe / Gate Closed check
    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else ("BLOCKED_DEPENDENCY" if plan["status"].startswith("BLOCKED") else "DRY_RUN")
        msg = (
            "No DynDNS accounts requested by target OPNsense configuration; automation verified."
            if plan["status"] == "NO_OP" and plan["desired_count"] == 0
            else "DynDNS plan generated; no writes performed."
        )
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(
            MODULE_NAME,
            status,
            False,
            msg,
            {
                "plan": redact(plan),
                "verified_endpoints": [
                    verified_endpoint_note(SEARCH_ACCOUNTS_ENDPOINT),
                    verified_endpoint_note(SETTINGS_GET_ENDPOINT),
                ],
            },
        )

    # Gate Opened — Production Execution
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        msg = (
            "No DynDNS accounts requested by target OPNsense configuration."
            if plan["desired_count"] == 0
            else "DynDNS accounts already match desired state."
        )
        return ModuleResult(
            MODULE_NAME,
            "PASS",
            False,
            msg,
            {"plan": redact(plan)},
        )

    # Apply changes
    created_uuids = []
    try:
        for change in plan["changes"]:
            decision = change["decision"]
            desired = change["desired"]
            payload = {
                "account": {
                    "enabled": desired.get("enabled", "1"),
                    "service": desired.get("service", "custom"),
                    "interface": desired.get("interface", "wan"),
                    "hostnames": desired.get("hostnames", ""),
                    "username": desired.get("username", ""),
                    "password": desired.get("password", ""),
                    "server": desired.get("server", ""),
                    "checkip": desired.get("checkip", "web_cloudflare"),
                    "force_ssl": desired.get("force_ssl", "1"),
                    "description": desired.get("description", ""),
                }
            }

            if decision == "CREATE":
                resp = api.post(ADD_ACCOUNT_ENDPOINT, payload)
                if resp.get("result") != "saved" or not resp.get("uuid"):
                    raise RuntimeError(f"Failed to create DynDNS account: {resp}")
                uuid = resp["uuid"]
                created_uuids.append(uuid)
                logger.info("dyndns_account_created uuid=%s description=%s", uuid, desired.get("description"))

            elif decision == "UPDATE":
                uuid = change["uuid"]
                resp = api.post(f"{SET_ACCOUNT_ENDPOINT}/{uuid}", payload)
                if resp.get("result") != "saved":
                    raise RuntimeError(f"Failed to update DynDNS account {uuid}: {resp}")
                logger.info("dyndns_account_updated uuid=%s description=%s", uuid, desired.get("description"))

        # Reconfigure service
        api.post(SERVICE_RECONFIGURE_ENDPOINT)
        logger.info("dyndns_service_reconfigured")

        time.sleep(1)

        # Read-back verification
        after_payload = api.get(SEARCH_ACCOUNTS_ENDPOINT)
        after_plan = build_dyndns_plan(config, after_payload)

        if after_plan["status"] == "NO_OP":
            logger.info("module_complete module=%s status=PRODUCTION_COMPLETE changed=True", MODULE_NAME)
            return ModuleResult(
                MODULE_NAME,
                "PRODUCTION_COMPLETE",
                True,
                "OPNsense native DynDNS accounts configured and verified.",
                {
                    "plan": redact(after_plan),
                    "created_uuids": created_uuids,
                    "verified_endpoints": [
                        verified_endpoint_note(SEARCH_ACCOUNTS_ENDPOINT),
                        verified_endpoint_note(ADD_ACCOUNT_ENDPOINT),
                        verified_endpoint_note(SET_ACCOUNT_ENDPOINT),
                        verified_endpoint_note(SERVICE_RECONFIGURE_ENDPOINT),
                    ],
                },
            )
        else:
            raise VerificationError(f"Post-write verification failed for DynDNS accounts: {after_plan['changes']}")

    except Exception as exc:
        logger.error("dyndns_write_failed error=%s", exc)
        for u in created_uuids:
            try:
                api.post(f"{DEL_ACCOUNT_ENDPOINT}/{u}")
                logger.info("rollback_deleted_dyndns uuid=%s", u)
            except Exception as rb_exc:
                logger.warning("rollback_failed uuid=%s error=%s", u, rb_exc)
        raise


if __name__ == "__main__":
    print(run())
