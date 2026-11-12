"""Module 17: OPNsense Native Blocklists / DNSBL.

Migrates pfSense pfBlockerNG business requirements to native OPNsense Unbound DNSBL
and firewall blocklist mechanisms without installing legacy pfSense packages.

Preserved Business Intent:
1. Native DNSBL domain blocking in Unbound resolver.
2. External blocklist feeds (AdGuard, EasyList, StevenBlack).
3. Explicit domain blocking (YouTube social block from legacy pfSense chngDNSBL.php).
4. Wildcard domain blocking (googlevideo.com).
5. Unbound DNSBL service trigger and reconfigure.
"""

import time
from typing import Any, Dict, List, Optional

from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import (
    ModuleResult,
    VerificationError,
    build_context,
    redact,
    require_api,
    verified_endpoint_note,
)

MODULE_NAME = "17_opnsense_blocklists"
SEARCH_DNSBL_ENDPOINT = "/api/unbound/settings/searchDnsbl"
GET_DNSBL_ENDPOINT = "/api/unbound/settings/getDnsbl"
ADD_DNSBL_ENDPOINT = "/api/unbound/settings/addDnsbl"
SET_DNSBL_ENDPOINT = "/api/unbound/settings/setDnsbl"
DEL_DNSBL_ENDPOINT = "/api/unbound/settings/delDnsbl"
RECONFIGURE_ENDPOINT = "/api/unbound/service/reconfigure"
DNSBL_SERVICE_ENDPOINT = "/api/unbound/service/dnsbl"

# Authoritative migration defaults based on pfSense Module 17 source analysis
DEFAULT_DESCRIPTION = "Office_DNSBL_Blocklist"
DEFAULT_FEEDS = "ag,el,sb"  # AdGuard, EasyList, StevenBlack
DEFAULT_BLOCKED_DOMAINS = "youtube.com"  # Social media block from pfSense
DEFAULT_WILDCARDS = "googlevideo.com"


def _split_csv(val: Any) -> List[str]:
    if not val:
        return []
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    return [x.strip() for x in str(val).split(",") if x.strip()]


def _join_csv(items: List[str], lower: bool = False) -> str:
    cleaned = [x.lower() if lower else x for x in items if x]
    return ",".join(sorted(set(cleaned)))


def desired_blocklists_state(config) -> Dict[str, Any]:
    """Extracts desired OPNsense blocklist settings from config.ini or authoritative defaults."""
    # Check if custom [blocklists] section exists in config
    desc = DEFAULT_DESCRIPTION
    feeds = DEFAULT_FEEDS
    blocked = DEFAULT_BLOCKED_DOMAINS
    wildcards = DEFAULT_WILDCARDS
    allowed = ""
    source_nets = ""

    try:
        import configparser
        parser = configparser.ConfigParser()
        parser.read(str(config.path), encoding="utf-8-sig")
        if parser.has_section("blocklists"):
            desc = parser.get("blocklists", "description", fallback=desc).strip()
            feeds = parser.get("blocklists", "feed_types", fallback=feeds).strip()
            blocked = parser.get("blocklists", "blocked_domains", fallback=blocked).strip()
            wildcards = parser.get("blocklists", "wildcard_domains", fallback=wildcards).strip()
            allowed = parser.get("blocklists", "allowed_domains", fallback=allowed).strip()
            source_nets = parser.get("blocklists", "source_nets", fallback=source_nets).strip()
    except Exception:
        pass

    return {
        "enabled": "1",
        "description": desc,
        "type": _join_csv(_split_csv(feeds)),
        "blocklists": _join_csv(_split_csv(blocked), lower=True),
        "wildcards": _join_csv(_split_csv(wildcards), lower=True),
        "allowlists": _join_csv(_split_csv(allowed), lower=True),
        "lists": "",
        "source_nets": source_nets,
        "address": "",
        "nxdomain": "0",
        "cache_ttl": "72000",
    }


def build_blocklists_plan(config, search_payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    desired = desired_blocklists_state(config)
    rows = search_payload.get("rows", []) if isinstance(search_payload, dict) else []

    # Find matching object by stable identity (description)
    match = None
    for r in rows:
        if str(r.get("description", "")).strip().lower() == desired["description"].lower():
            match = r
            break

    changes = []
    if match is None:
        changes.append({
            "object": desired["description"],
            "decision": "CREATE",
            "desired": desired,
        })
    else:
        diffs = {}
        # Compare enabled
        if str(match.get("enabled", "0")) != desired["enabled"]:
            diffs["enabled"] = {"current": match.get("enabled"), "desired": desired["enabled"]}

        # Compare feed types
        cur_types = set(_split_csv(match.get("type", "")))
        des_types = set(_split_csv(desired["type"]))
        if cur_types != des_types:
            diffs["type"] = {"current": _join_csv(list(cur_types)), "desired": desired["type"]}

        # Compare blocklists (blocked domains)
        cur_blocked = set(d.lower() for d in _split_csv(match.get("blocklists", "")))
        des_blocked = set(d.lower() for d in _split_csv(desired["blocklists"]))
        if cur_blocked != des_blocked:
            diffs["blocklists"] = {"current": _join_csv(list(cur_blocked)), "desired": desired["blocklists"]}

        # Compare wildcards
        cur_wild = set(d.lower() for d in _split_csv(match.get("wildcards", "")))
        des_wild = set(d.lower() for d in _split_csv(desired["wildcards"]))
        if cur_wild != des_wild:
            diffs["wildcards"] = {"current": _join_csv(list(cur_wild)), "desired": desired["wildcards"]}

        # Compare allowlists
        cur_allow = set(d.lower() for d in _split_csv(match.get("allowlists", "")))
        des_allow = set(d.lower() for d in _split_csv(desired["allowlists"]))
        if cur_allow != des_allow:
            diffs["allowlists"] = {"current": _join_csv(list(cur_allow)), "desired": desired["allowlists"]}

        if diffs:
            changes.append({
                "object": desired["description"],
                "uuid": match.get("uuid"),
                "decision": "UPDATE",
                "diffs": diffs,
                "desired": desired,
            })

    status = "NO_OP" if not changes else "DRY_RUN_READY"
    approval_allowed = (
        not config.dry_run
        and not config.api.read_only
        and (
            getattr(config.module_approvals, "blocklists_approved", False)
            or getattr(config.module_approvals, "pfblocker_approved", False)
        )
    )

    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not (
        getattr(config.module_approvals, "blocklists_approved", False)
        or getattr(config.module_approvals, "pfblocker_approved", False)
    ):
        reasons.append("blocklists_approved/pfblocker_approved gate is false")

    return {
        "status": status,
        "pfSense_intent": "Preserve pfBlockerNG DNSBL domain blocking, external feeds, and scheduled social media blocks (YouTube) using native OPNsense Unbound DNSBL.",
        "opnsense_equivalent": "OPNsense native Unbound DNSBL (/api/unbound/settings/addDnsbl and searchDnsbl).",
        "desired_state": desired,
        "match": match,
        "changes": changes,
        "approval_gate": {
            "allowed": approval_allowed,
            "reasons": reasons,
        },
        "api_paths": {
            "search_dnsbl": SEARCH_DNSBL_ENDPOINT,
            "get_dnsbl": GET_DNSBL_ENDPOINT + "/{uuid}",
            "add_dnsbl": ADD_DNSBL_ENDPOINT,
            "set_dnsbl": SET_DNSBL_ENDPOINT + "/{uuid}",
            "del_dnsbl": DEL_DNSBL_ENDPOINT + "/{uuid}",
            "reconfigure": RECONFIGURE_ENDPOINT,
            "dnsbl_service": DNSBL_SERVICE_ENDPOINT,
        },
        "rollback_plan": "delete created DNSBL entry via /api/unbound/settings/delDnsbl/{uuid} if write fails",
    }


def run(config_path: str = "config.ini", context=None) -> ModuleResult:
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for OPNsense DNSBL discovery.")

    api = require_api(context)
    search_payload = api.get(SEARCH_DNSBL_ENDPOINT)
    plan = build_blocklists_plan(config, search_payload)
    context.validation_results[MODULE_NAME] = plan

    # Safe / Gate Closed check
    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else "DRY_RUN"
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(
            MODULE_NAME,
            status,
            False,
            "OPNsense DNSBL blocklist plan generated; no writes performed.",
            {
                "plan": redact(plan),
                "verified_endpoints": [
                    verified_endpoint_note(SEARCH_DNSBL_ENDPOINT),
                    verified_endpoint_note(GET_DNSBL_ENDPOINT),
                ],
            },
        )

    # Gate Opened — Production Execution
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(
            MODULE_NAME,
            "PASS",
            False,
            "OPNsense DNSBL blocklists already match desired state.",
            {"plan": redact(plan)},
        )

    # Apply changes
    created_uuid = None
    try:
        for change in plan["changes"]:
            decision = change["decision"]
            desired = change["desired"]
            payload = {
                "blocklist": {
                    "enabled": desired["enabled"],
                    "type": desired["type"],
                    "lists": desired["lists"],
                    "allowlists": desired["allowlists"],
                    "blocklists": desired["blocklists"],
                    "wildcards": desired["wildcards"],
                    "source_nets": desired["source_nets"],
                    "address": desired["address"],
                    "nxdomain": desired["nxdomain"],
                    "cache_ttl": desired["cache_ttl"],
                    "description": desired["description"],
                }
            }

            if decision == "CREATE":
                resp = api.post(ADD_DNSBL_ENDPOINT, payload)
                if resp.get("result") != "saved" or not resp.get("uuid"):
                    raise RuntimeError(f"Failed to create DNSBL entry: {resp}")
                created_uuid = resp["uuid"]
                logger.info("dnsbl_created uuid=%s description=%s", created_uuid, desired["description"])

            elif decision == "UPDATE":
                uuid = change["uuid"]
                resp = api.post(f"{SET_DNSBL_ENDPOINT}/{uuid}", payload)
                if resp.get("result") != "saved":
                    raise RuntimeError(f"Failed to update DNSBL entry {uuid}: {resp}")
                logger.info("dnsbl_updated uuid=%s description=%s", uuid, desired["description"])

        # Reconfigure Unbound service
        api.post(RECONFIGURE_ENDPOINT)
        logger.info("unbound_reconfigured")

        # Trigger DNSBL update
        try:
            api.post(DNSBL_SERVICE_ENDPOINT)
            logger.info("dnsbl_service_updated")
        except Exception as exc:
            logger.warning("dnsbl_service_trigger_note note=%s", exc)

        time.sleep(1)

        # Read-back verification
        after_payload = api.get(SEARCH_DNSBL_ENDPOINT)
        after_plan = build_blocklists_plan(config, after_payload)

        if after_plan["status"] == "NO_OP":
            logger.info("module_complete module=%s status=PRODUCTION_COMPLETE changed=True", MODULE_NAME)
            return ModuleResult(
                MODULE_NAME,
                "PRODUCTION_COMPLETE",
                True,
                "OPNsense native DNSBL blocklist configured and verified.",
                {
                    "plan": redact(after_plan),
                    "created_uuid": created_uuid,
                    "verified_endpoints": [
                        verified_endpoint_note(SEARCH_DNSBL_ENDPOINT),
                        verified_endpoint_note(ADD_DNSBL_ENDPOINT),
                        verified_endpoint_note(SET_DNSBL_ENDPOINT),
                        verified_endpoint_note(RECONFIGURE_ENDPOINT),
                    ],
                },
            )
        else:
            raise VerificationError(f"Post-write verification failed for DNSBL blocklists: {after_plan['changes']}")

    except Exception as exc:
        logger.error("blocklists_write_failed error=%s", exc)
        if created_uuid:
            try:
                api.post(f"{DEL_DNSBL_ENDPOINT}/{created_uuid}")
                logger.info("rollback_deleted_dnsbl uuid=%s", created_uuid)
            except Exception as rb_exc:
                logger.warning("rollback_failed uuid=%s error=%s", created_uuid, rb_exc)
        raise


if __name__ == "__main__":
    print(run())
