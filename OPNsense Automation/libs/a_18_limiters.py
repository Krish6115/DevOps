import re
import time
from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import (
    ModuleResult,
    build_context,
    require_api,
    verified_endpoint_note,
    redact,
    VerificationError,
)


MODULE_NAME = "18_limiters"
TS_GET_ENDPOINT = "/api/trafficshaper/settings/get"
TS_SEARCH_PIPES = "/api/trafficshaper/settings/searchPipes"
TS_ADD_PIPE = "/api/trafficshaper/settings/addPipe"
TS_SET_PIPE = "/api/trafficshaper/settings/setPipe"
TS_DEL_PIPE = "/api/trafficshaper/settings/delPipe"
TS_SEARCH_RULES = "/api/trafficshaper/settings/searchRules"
TS_ADD_RULE = "/api/trafficshaper/settings/addRule"
TS_SET_RULE = "/api/trafficshaper/settings/setRule"
TS_DEL_RULE = "/api/trafficshaper/settings/delRule"
TS_RECONFIGURE_ENDPOINT = "/api/trafficshaper/service/reconfigure"

SPEED_UNIT_MAP = {
    "KBPS": "Kbit",
    "MBPS": "Mbit",
    "GBPS": "Gbit",
    "BPS": "bit",
    "KB": "Kbit",
    "MB": "Mbit",
    "GB": "Gbit",
}


def _parse_speed(value):
    value = str(value or "").strip().upper()
    match = re.match(r"^([0-9]+(?:\.[0-9]+)?)([KMGT]?BPS|[KMGT]?B)?$", value)
    if not match or not match.group(1):
        return {"raw": value, "valid": False}
    raw_unit = match.group(2) or "MBPS"
    unit = SPEED_UNIT_MAP.get(raw_unit, "Mbit")
    return {"raw": value, "value": match.group(1), "unit": unit, "valid": True}


def _desired_limiters(config):
    desired = []
    if not hasattr(config, "wan") or not hasattr(config.wan, "names"):
        return desired
    upload_speeds = getattr(config.wan, "upload_speeds", [])
    download_speeds = getattr(config.wan, "download_speeds", [])
    interface_ids = getattr(config.wan, "ids", [])
    for index, name in enumerate(config.wan.names):
        upload = _parse_speed(upload_speeds[index] if index < len(upload_speeds) else "")
        download = _parse_speed(download_speeds[index] if index < len(download_speeds) else "")
        if_id = interface_ids[index] if index < len(interface_ids) else name.lower()
        desired.append({
            "interface_name": name,
            "interface_id": if_id,
            "upload_limiter": "Upload_" + name,
            "download_limiter": "Download_" + name,
            "upload_speed": upload,
            "download_speed": download,
        })
    return desired


def build_limiter_plan(config, shaper_payload=None, rules_payload=None):
    desired = _desired_limiters(config)
    conflicts = []

    # Parse existing pipes
    existing_pipes = {}
    if isinstance(shaper_payload, dict):
        # Could be from get or searchPipes
        rows = shaper_payload.get("rows")
        if rows is None:
            pipe_data = shaper_payload.get("ts", {}).get("pipes", {}).get("pipe", [])
            rows = pipe_data if isinstance(pipe_data, list) else ([pipe_data] if pipe_data else [])
        for r in rows:
            descr = r.get("description", "").strip()
            if descr:
                existing_pipes[descr.lower()] = r

    # Parse existing rules
    existing_rules = {}
    if isinstance(rules_payload, dict):
        rows = rules_payload.get("rows")
        if rows is None:
            rule_data = rules_payload.get("ts", {}).get("rules", {}).get("rule", [])
            rows = rule_data if isinstance(rule_data, list) else ([rule_data] if rule_data else [])
        for r in rows:
            descr = r.get("description", "").strip()
            if descr:
                existing_rules[descr.lower()] = r

    diff = []
    for item in desired:
        if not item["upload_speed"].get("valid") or not item["download_speed"].get("valid"):
            conflicts.append({
                "type": "missing_speed_config",
                "interface": item["interface_name"],
                "message": "WAN upload/download speed is not available in OPNsense config.ini.",
            })

        # Upload pipe
        up_name = item["upload_limiter"]
        up_key = up_name.lower()
        if up_key in existing_pipes:
            curr = existing_pipes[up_key]
            curr_bw = str(curr.get("bandwidth", "")).strip()
            curr_metric = curr.get("bandwidthMetric", "")
            target_bw = str(item["upload_speed"].get("value", "")).strip()
            target_metric = item["upload_speed"].get("unit", "")
            if curr_bw == target_bw and curr_metric == target_metric:
                diff.append({"type": "pipe", "name": up_name, "decision": "NO_OP", "uuid": curr.get("uuid", "")})
            else:
                diff.append({
                    "type": "pipe",
                    "name": up_name,
                    "decision": "UPDATE",
                    "uuid": curr.get("uuid", ""),
                    "payload": {
                        "pipe": {
                            "enabled": "1",
                            "bandwidth": target_bw,
                            "bandwidthMetric": target_metric,
                            "description": up_name,
                        }
                    },
                })
        else:
            diff.append({
                "type": "pipe",
                "name": up_name,
                "decision": "CREATE",
                "payload": {
                    "pipe": {
                        "enabled": "1",
                        "bandwidth": str(item["upload_speed"].get("value", "")),
                        "bandwidthMetric": item["upload_speed"].get("unit", "Mbit"),
                        "description": up_name,
                    }
                },
            })

        # Download pipe
        down_name = item["download_limiter"]
        down_key = down_name.lower()
        if down_key in existing_pipes:
            curr = existing_pipes[down_key]
            curr_bw = str(curr.get("bandwidth", "")).strip()
            curr_metric = curr.get("bandwidthMetric", "")
            target_bw = str(item["download_speed"].get("value", "")).strip()
            target_metric = item["download_speed"].get("unit", "")
            if curr_bw == target_bw and curr_metric == target_metric:
                diff.append({"type": "pipe", "name": down_name, "decision": "NO_OP", "uuid": curr.get("uuid", "")})
            else:
                diff.append({
                    "type": "pipe",
                    "name": down_name,
                    "decision": "UPDATE",
                    "uuid": curr.get("uuid", ""),
                    "payload": {
                        "pipe": {
                            "enabled": "1",
                            "bandwidth": target_bw,
                            "bandwidthMetric": target_metric,
                            "description": down_name,
                        }
                    },
                })
        else:
            diff.append({
                "type": "pipe",
                "name": down_name,
                "decision": "CREATE",
                "payload": {
                    "pipe": {
                        "enabled": "1",
                        "bandwidth": str(item["download_speed"].get("value", "")),
                        "bandwidthMetric": item["download_speed"].get("unit", "Mbit"),
                        "description": down_name,
                    }
                },
            })

        # Upload rule (outbound on interface)
        up_rule_name = "Rule_" + up_name
        up_rule_key = up_rule_name.lower()
        if up_rule_key in existing_rules:
            curr_r = existing_rules[up_rule_key]
            diff.append({"type": "rule", "name": up_rule_name, "decision": "NO_OP", "uuid": curr_r.get("uuid", "")})
        else:
            diff.append({
                "type": "rule",
                "name": up_rule_name,
                "pipe_name": up_name,
                "interface": item["interface_id"],
                "direction": "out",
                "decision": "CREATE",
            })

        # Download rule (inbound on interface)
        down_rule_name = "Rule_" + down_name
        down_rule_key = down_rule_name.lower()
        if down_rule_key in existing_rules:
            curr_r = existing_rules[down_rule_key]
            diff.append({"type": "rule", "name": down_rule_name, "decision": "NO_OP", "uuid": curr_r.get("uuid", "")})
        else:
            diff.append({
                "type": "rule",
                "name": down_rule_name,
                "pipe_name": down_name,
                "interface": item["interface_id"],
                "direction": "in",
                "decision": "CREATE",
            })

    if conflicts:
        status = "BLOCKED_INPUT_DATA"
    elif diff and all(item["decision"] == "NO_OP" for item in diff):
        status = "NO_OP"
    else:
        status = "DRY_RUN_READY"

    return {
        "status": status,
        "pfSense_intent": "Create upload/download limiters, queues, and matching floating rules per WAN.",
        "opnsense_equivalent": "OPNsense traffic shaper settings plus matching filter rules.",
        "desired_limiters": desired,
        "diff": diff,
        "conflicts": conflicts,
        "api_paths": {
            "get": TS_GET_ENDPOINT,
            "search_pipes": TS_SEARCH_PIPES,
            "add_pipe": TS_ADD_PIPE,
            "search_rules": TS_SEARCH_RULES,
            "add_rule": TS_ADD_RULE,
            "reconfigure": TS_RECONFIGURE_ENDPOINT,
        },
        "rollback_plan": "delete newly created limiter pipes and rules by UUID",
    }


def _approval_gate(config, conflicts):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not config.module_approvals.limiters_approved:
        reasons.append("limiters_approved is false")
    if conflicts:
        reasons.append("plan has conflicts")
    return {"allowed": not reasons, "reasons": reasons}


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for traffic shaper discovery.")

    api = require_api(context)
    try:
        shaper_payload = api.get(TS_SEARCH_PIPES)
        rules_payload = api.get(TS_SEARCH_RULES)
    except Exception as exc:
        return ModuleResult(MODULE_NAME, "BLOCKED_SCHEMA", False, "Traffic shaper settings API is unavailable.", {"error": str(exc)})

    plan = build_limiter_plan(config, shaper_payload, rules_payload)
    plan["approval_gate"] = _approval_gate(config, plan["conflicts"])
    context.validation_results[MODULE_NAME] = plan

    if not plan["approval_gate"]["allowed"]:
        status = "PASS" if plan["status"] == "NO_OP" else ("BLOCKED_INPUT_DATA" if plan["conflicts"] else "DRY_RUN")
        logger.info("module_complete module=%s status=%s plan_status=%s", MODULE_NAME, status, plan["status"])
        return ModuleResult(
            MODULE_NAME,
            status,
            False,
            "Limiter plan generated; no writes performed.",
            {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(TS_SEARCH_PIPES), verified_endpoint_note(TS_SEARCH_RULES)]},
        )

    # Gate open — production write
    if plan["status"] == "NO_OP":
        logger.info("module_complete module=%s status=PASS plan_status=NO_OP", MODULE_NAME)
        return ModuleResult(MODULE_NAME, "PASS", False, "Traffic shaper limiters and rules already match desired state.", {"plan": redact(plan)})

    created_pipes = []
    created_rules = []
    pipe_uuid_map = {}

    # Seed pipe_uuid_map with existing pipes
    for r in shaper_payload.get("rows", []):
        descr = r.get("description", "").strip()
        if descr and r.get("uuid"):
            pipe_uuid_map[descr.lower()] = r["uuid"]

    try:
        # Step 1: Create or update pipes
        for item in plan["diff"]:
            if item["type"] != "pipe":
                continue
            if item["decision"] == "CREATE":
                resp = api.post(TS_ADD_PIPE, item["payload"])
                if resp.get("result") != "saved" or not resp.get("uuid"):
                    raise RuntimeError(f"Failed to create pipe {item['name']}: {resp}")
                uuid = resp["uuid"]
                pipe_uuid_map[item["name"].lower()] = uuid
                created_pipes.append({"name": item["name"], "uuid": uuid})
                logger.info("trafficshaper_pipe_created name=%s uuid=%s", item["name"], uuid)
            elif item["decision"] == "UPDATE":
                uuid = item["uuid"]
                resp = api.post(f"{TS_SET_PIPE}/{uuid}", item["payload"])
                if resp.get("result") != "saved":
                    raise RuntimeError(f"Failed to update pipe {item['name']} ({uuid}): {resp}")
                pipe_uuid_map[item["name"].lower()] = uuid
                logger.info("trafficshaper_pipe_updated name=%s uuid=%s", item["name"], uuid)

        # Step 2: Create or update rules
        for item in plan["diff"]:
            if item["type"] != "rule":
                continue
            if item["decision"] == "CREATE":
                pipe_name = item["pipe_name"]
                target_pipe_uuid = pipe_uuid_map.get(pipe_name.lower())
                if not target_pipe_uuid:
                    raise RuntimeError(f"Target pipe {pipe_name} has no UUID for rule {item['name']}")
                rule_payload = {
                    "rule": {
                        "enabled": "1",
                        "sequence": "1",
                        "interface": item["interface"],
                        "proto": "ip",
                        "direction": item["direction"],
                        "target": target_pipe_uuid,
                        "description": item["name"],
                    }
                }
                resp = api.post(TS_ADD_RULE, rule_payload)
                if resp.get("result") != "saved" or not resp.get("uuid"):
                    raise RuntimeError(f"Failed to create rule {item['name']}: {resp}")
                uuid = resp["uuid"]
                created_rules.append({"name": item["name"], "uuid": uuid})
                logger.info("trafficshaper_rule_created name=%s uuid=%s target_pipe=%s", item["name"], uuid, target_pipe_uuid)

        # Step 3: Reconfigure service
        reconf_resp = api.post(TS_RECONFIGURE_ENDPOINT)
        logger.info("trafficshaper_reconfigure status=%s", reconf_resp.get("status"))

        time.sleep(1)

        # Step 4: Direct live read-back verification
        after_pipes = api.get(TS_SEARCH_PIPES)
        after_rules = api.get(TS_SEARCH_RULES)
        after_plan = build_limiter_plan(config, after_pipes, after_rules)

        changed = bool(created_pipes or created_rules)
        if after_plan["status"] == "NO_OP" or all(i["decision"] == "NO_OP" for i in after_plan["diff"]):
            logger.info("module_complete module=%s status=PASS changed=%s created_pipes=%s created_rules=%s",
                        MODULE_NAME, changed, len(created_pipes), len(created_rules))
            return ModuleResult(
                MODULE_NAME,
                "PASS",
                changed,
                f"Traffic shaper limiters and rules written and verified. Pipes: {len(created_pipes)}, Rules: {len(created_rules)}.",
                {
                    "created_pipes": created_pipes,
                    "created_rules": created_rules,
                    "after_plan_status": after_plan["status"],
                },
            )
        else:
            unresolved = [i for i in after_plan["diff"] if i["decision"] != "NO_OP"]
            raise VerificationError(f"Post-write verification failed; unresolved diffs: {unresolved}")

    except Exception as exc:
        logger.error("trafficshaper_write_failed error=%s", exc)
        # Rollback newly created rules and pipes
        for r in created_rules:
            try:
                api.post(f"{TS_DEL_RULE}/{r['uuid']}")
                logger.info("trafficshaper_rollback_rule uuid=%s", r["uuid"])
            except Exception as rb_exc:
                logger.warning("trafficshaper_rollback_rule_failed uuid=%s error=%s", r["uuid"], rb_exc)
        for p in created_pipes:
            try:
                api.post(f"{TS_DEL_PIPE}/{p['uuid']}")
                logger.info("trafficshaper_rollback_pipe uuid=%s", p["uuid"])
            except Exception as rb_exc:
                logger.warning("trafficshaper_rollback_pipe_failed uuid=%s error=%s", p["uuid"], rb_exc)
        try:
            api.post(TS_RECONFIGURE_ENDPOINT)
        except Exception:
            pass
        raise


if __name__ == "__main__":
    print(run())
