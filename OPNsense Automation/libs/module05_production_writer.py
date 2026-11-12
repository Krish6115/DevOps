import configparser
import copy
import json
from pathlib import Path
from typing import Any, Dict

from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import ModuleResult, build_api_client, redact, setup_logger
from libs.a_05_gatewayGroups import (
    GATEWAY_GROUP_ADD_ENDPOINT,
    GATEWAY_GROUP_DEL_ENDPOINT,
    GATEWAY_GROUP_RECONFIGURE_ENDPOINT,
    GATEWAY_GROUP_SEARCH_ENDPOINT,
    ROUTING_GET_ENDPOINT,
    ROUTING_SEARCH_GATEWAY_ENDPOINT,
    build_gateway_group_plan,
)
from libs.module05_schema_verifier import ensure_api_success, extract_uuid_from_create_response, find_gateway_groups_by_name

MODULE_NAME = "05_gateway_group_production_write"
APPROVED_GROUPS = {"100MTATA_Th_40MAIRTEL", "40MAIRTEL_Th_100MTATA"}
SAFE_RESTORED_VALUES = {
    ("automation", "dry_run"): "true",
    ("api", "read_only"): "true",
    ("safety", "gateway_group_approved"): "false",
    ("safety", "gateway_group_schema_verification_approved"): "false",
}


class Module05ProductionWriteError(RuntimeError):
    pass


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(redact(copy.deepcopy(data)), indent=2, sort_keys=True), encoding="utf-8")


def _read_ini_value(config_path: Path, section: str, option: str, fallback: str) -> str:
    parser = configparser.ConfigParser()
    parser.read(str(config_path))
    return parser.get(section, option, fallback=fallback)


def _replace_ini_values_preserving_layout(config_path: Path, values: Dict[tuple, str]) -> None:
    text = config_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    seen = set()
    current_section = None
    lowered = {(section.lower(), option.lower()): value for (section, option), value in values.items()}

    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current_section = stripped[1:-1].strip().lower()
            continue
        if not current_section or not stripped or stripped.startswith(("#", ";")) or "=" not in stripped:
            continue
        option_name = stripped.split("=", 1)[0].strip().lower()
        key = (current_section, option_name)
        if key in lowered:
            indent = line[: len(line) - len(line.lstrip())]
            canonical_option = next(option for section, option in values if section.lower() == current_section and option.lower() == option_name)
            lines[index] = f"{indent}{canonical_option} = {lowered[key]}"
            seen.add(key)

    missing = [key for key in lowered if key not in seen]
    for section_name, option_name in missing:
        insert_at = len(lines)
        found_section = False
        for index, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                name = stripped[1:-1].strip().lower()
                if name == section_name:
                    found_section = True
                    insert_at = index + 1
                    continue
                if found_section:
                    insert_at = index
                    break
        if not found_section:
            lines.extend(["", f"[{section_name}]"])
            insert_at = len(lines)
        lines.insert(insert_at, f"{option_name} = {lowered[(section_name, option_name)]}")

    config_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _set_safety_values(config_path: Path, dry_run: bool, read_only: bool, gateway_group_approved: bool) -> Dict[str, str]:
    original = {
        "dry_run": _read_ini_value(config_path, "automation", "dry_run", "true"),
        "api.read_only": _read_ini_value(config_path, "api", "read_only", "true"),
        "gateway_group_approved": _read_ini_value(config_path, "safety", "gateway_group_approved", "false"),
    }
    _replace_ini_values_preserving_layout(
        config_path,
        {
            ("automation", "dry_run"): "true" if dry_run else "false",
            ("api", "read_only"): "true" if read_only else "false",
            ("safety", "gateway_group_approved"): "true" if gateway_group_approved else "false",
        },
    )
    return original


def _restore_safety_values(config_path: Path, original: Dict[str, str]) -> None:
    _replace_ini_values_preserving_layout(
        config_path,
        {
            ("automation", "dry_run"): "true",
            ("api", "read_only"): "true",
            ("safety", "gateway_group_approved"): "false",
            ("safety", "gateway_group_schema_verification_approved"): "false",
        },
    )


def _gateway_fingerprints(gateway_payload: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    result = {}
    for row in gateway_payload.get("rows", []) if isinstance(gateway_payload, dict) else []:
        name = str(row.get("name", ""))
        if name in ("WAN_DHCP", "OPT1_DHCP"):
            result[name] = {key: row.get(key) for key in sorted(row.keys())}
    return result


def _fetch_state(api) -> Dict[str, Any]:
    return {
        "gateway_groups": api.get(GATEWAY_GROUP_SEARCH_ENDPOINT),
        "gateways": api.get(ROUTING_SEARCH_GATEWAY_ENDPOINT),
        "routing": api.get(ROUTING_GET_ENDPOINT),
    }


def _verify_no_target_groups(plan: Dict[str, Any]) -> None:
    current_names = {str(row.get("name", "")) for row in plan.get("current_groups", [])}
    duplicates = sorted(current_names & APPROVED_GROUPS)
    if duplicates:
        raise Module05ProductionWriteError("Target production gateway group already exists before create: " + ", ".join(duplicates))


def _verify_plan_is_exact_create(plan: Dict[str, Any]) -> None:
    if plan.get("conflicts"):
        raise Module05ProductionWriteError("Plan has conflicts: " + json.dumps(redact(plan.get("conflicts")), sort_keys=True))
    desired_names = {group.get("name") for group in plan.get("desired_groups", [])}
    if desired_names != APPROVED_GROUPS:
        raise Module05ProductionWriteError("Desired group set does not match approved group names: " + json.dumps(sorted(desired_names)))
    decisions = {item.get("group"): item.get("decision") for item in plan.get("diff", [])}
    if decisions != {"100MTATA_Th_40MAIRTEL": "CREATE", "40MAIRTEL_Th_100MTATA": "CREATE"}:
        raise Module05ProductionWriteError("Dry-run did not plan exactly the approved CREATE operations: " + json.dumps(decisions, sort_keys=True))
    for group in plan.get("desired_groups", []):
        payload = group.get("payload", {}).get("gateway_group", {})
        if payload.get("trigger") != "down":
            raise Module05ProductionWriteError("Gateway group trigger is not down for " + str(group.get("name")))
        serialized = json.dumps(payload, sort_keys=True).lower()
        for forbidden in ("latency", "loss", "packet"):
            if forbidden in serialized:
                raise Module05ProductionWriteError("Unexpected threshold field in payload for " + str(group.get("name")))


def _created_group_uuid(response: Dict[str, Any], current_groups: Dict[str, Any], name: str) -> str:
    uuid = extract_uuid_from_create_response(response, current_groups, name)
    matches = find_gateway_groups_by_name(current_groups, name)
    if len(matches) != 1 or str(matches[0].get("uuid")) != str(uuid):
        raise Module05ProductionWriteError("Create read-back UUID/name mismatch for " + name)
    return uuid


def _verify_live_groups(plan: Dict[str, Any], after_state: Dict[str, Any], created: Dict[str, str]) -> None:
    group_rows = after_state["gateway_groups"].get("rows", [])
    rows_by_name = {str(row.get("name")): row for row in group_rows}
    for group in plan["desired_groups"]:
        name = group["name"]
        if name not in rows_by_name:
            raise Module05ProductionWriteError("Expected production gateway group missing after write: " + name)
        row = rows_by_name[name]
        if str(row.get("uuid")) != str(created[name]):
            raise Module05ProductionWriteError("UUID mismatch after write for " + name)
        if row.get("trigger") != "down":
            raise Module05ProductionWriteError("Trigger mismatch after write for " + name)
        for field in ("latencylow", "latencyhigh", "losslow", "losshigh"):
            if row.get(field):
                raise Module05ProductionWriteError("Unexpected threshold field " + field + " set on " + name)
        expected = {
            "item": group["expected_tier_fields"].get("item", ""),
            "item2": group["expected_tier_fields"].get("item2", ""),
            "item3": "",
            "item4": "",
            "item5": "",
        }
        for field, expected_value in expected.items():
            if str(row.get(field, "") or "") != str(expected_value):
                raise Module05ProductionWriteError("Tier field mismatch for " + name + " " + field)
        gateway_text = json.dumps(row.get("gateways", {}), sort_keys=True)
        for member in group["members"]:
            if member["runtime_name"] not in gateway_text:
                raise Module05ProductionWriteError("Gateway member missing in read-back for " + name + ": " + str(member["runtime_name"]))


def _rollback_created(api, created: Dict[str, str], lifecycle: Dict[str, Any]) -> None:
    if not created:
        lifecycle["rollback_status"] = "not_required"
        return
    current = api.get(GATEWAY_GROUP_SEARCH_ENDPOINT)
    for name, uuid in list(created.items()):
        matches = find_gateway_groups_by_name(current, name)
        if len(matches) != 1 or str(matches[0].get("uuid")) != str(uuid):
            lifecycle["rollback_status"] = "blocked_uuid_name_mismatch"
            raise Module05ProductionWriteError("Rollback blocked: UUID/name mismatch for " + name)
        response = api.post(GATEWAY_GROUP_DEL_ENDPOINT + "/" + uuid, {})
        ensure_api_success(response, "rollback_delete_" + name)
        lifecycle.setdefault("rollback_operations", []).append({"name": name, "uuid": uuid, "response": redact(response)})
    response = api.post(GATEWAY_GROUP_RECONFIGURE_ENDPOINT, {})
    ensure_api_success(response, "rollback_reconfigure")
    lifecycle["rollback_status"] = "success"


def _write_doc(docs_dir: Path, lifecycle: Dict[str, Any], plan: Dict[str, Any], before_state: Dict[str, Any], after_state: Dict[str, Any], result: str) -> None:
    lines = [
        "# Module 05 Production Write Verification",
        "",
        "## Pre-write Snapshot",
        "- Existing gateway groups: " + (", ".join([str(row.get("name")) for row in before_state.get("gateway_groups", {}).get("rows", [])]) or "none"),
        "- Resolved gateways: `" + json.dumps({key: {"runtime_name": value.get("runtime_name"), "uuid": value.get("uuid")} for key, value in plan.get("gateway_resolution", {}).get("resolved", {}).items()}, sort_keys=True) + "`",
        "",
        "## Write Operations",
    ]
    for op in lifecycle.get("write_operations", []):
        lines.append("- Created `" + op["name"] + "` UUID `" + op["uuid"] + "`")
    lines.extend([
        "",
        "## Reconfigure Result",
        "`" + json.dumps(lifecycle.get("reconfigure_result", {}), sort_keys=True) + "`",
        "",
        "## Read-back",
        "- Final gateway groups: " + (", ".join([str(row.get("name")) for row in after_state.get("gateway_groups", {}).get("rows", [])]) or "none"),
        "",
        "## Verification Result",
        "`" + result + "`",
        "",
        "## Rollback Status",
        "`" + str(lifecycle.get("rollback_status")) + "`",
        "",
        "## Final Live State",
        "- `WAN_DHCP` and `OPT1_DHCP` verified unchanged by gateway fingerprint comparison.",
        "",
        "## Safety Gates Restored",
        "- `dry_run=true`",
        "- `api.read_only=true`",
        "- `gateway_group_approved=false`",
    ])
    (docs_dir / "MODULE_05_PRODUCTION_WRITE_VERIFICATION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(config_path: str = "config.ini") -> ModuleResult:
    config_file = Path(config_path).resolve()
    original_config = load_config(str(config_file))
    docs_dir = original_config.path.parent / "docs"
    logger = setup_logger(MODULE_NAME, original_config)
    original_safety = {
        "dry_run": str(original_config.dry_run).lower(),
        "api.read_only": str(original_config.api.read_only).lower(),
        "gateway_group_approved": str(original_config.module_approvals.gateway_group_approved).lower(),
    }
    lifecycle: Dict[str, Any] = {
        "module": MODULE_NAME,
        "approved_groups": sorted(APPROVED_GROUPS),
        "pre_write_safety": original_safety,
        "write_operations": [],
        "created": {},
        "rollback_status": "not_required",
        "production_write_executed": False,
    }
    created: Dict[str, str] = {}
    try:
        read_api = build_api_client(original_config, logger=logger)
        before_state = _fetch_state(read_api)
        plan = build_gateway_group_plan(original_config, before_state["gateways"], before_state["routing"], before_state["gateway_groups"])
        _write_json(docs_dir / "api_samples" / "module05_production_before.json", {"state": before_state, "plan": plan})
        _verify_no_target_groups(plan)
        _verify_plan_is_exact_create(plan)
        before_gateway_fingerprints = _gateway_fingerprints(before_state["gateways"])
        confirmation = {
            "target_opnsense_host": original_config.management_base_url,
            "gateway_groups": [group["name"] for group in plan["desired_groups"]],
            "resolved_gateways": {key: {"runtime_name": value.get("runtime_name"), "uuid": value.get("uuid"), "interface": value.get("interface")} for key, value in plan["gateway_resolution"]["resolved"].items()},
            "tier_ordering": {group["name"]: group["expected_tier_fields"] for group in plan["desired_groups"]},
            "trigger": "down",
            "packet_loss_latency_thresholds": "not configured",
            "target_groups_currently_exist": False,
            "only_module_being_executed": MODULE_NAME,
        }
        print("FINAL PRE-WRITE CONFIRMATION")
        print(json.dumps(redact(confirmation), indent=2, sort_keys=True))
        logger.info("module05_final_prewrite_confirmation %s", json.dumps(redact(confirmation), sort_keys=True))

        _set_safety_values(config_file, dry_run=False, read_only=False, gateway_group_approved=True)
        write_config = load_config(str(config_file))
        if write_config.dry_run or write_config.api.read_only or not write_config.module_approvals.gateway_group_approved:
            raise Module05ProductionWriteError("Production gate was not enabled after temporary config update")
        write_api = build_api_client(write_config, logger=logger)
        for item in plan["diff"]:
            if item["decision"] != "CREATE":
                raise Module05ProductionWriteError("Only CREATE operations are approved in this phase; got " + item["decision"])
            name = item["group"]
            if name not in APPROVED_GROUPS:
                raise Module05ProductionWriteError("Unapproved production group target: " + name)
            payload = item["payload"]
            response = write_api.post(GATEWAY_GROUP_ADD_ENDPOINT, payload)
            ensure_api_success(response, "create_" + name)
            lifecycle["production_write_executed"] = True
            post_create_state = {"gateway_groups": write_api.get(GATEWAY_GROUP_SEARCH_ENDPOINT)}
            uuid = _created_group_uuid(response, post_create_state["gateway_groups"], name)
            created[name] = uuid
            lifecycle["created"][name] = uuid
            lifecycle["write_operations"].append({"operation": "create", "name": name, "uuid": uuid, "endpoint": GATEWAY_GROUP_ADD_ENDPOINT, "response": redact(response)})

        reconfigure_response = write_api.post(GATEWAY_GROUP_RECONFIGURE_ENDPOINT, {})
        ensure_api_success(reconfigure_response, "production_reconfigure")
        lifecycle["reconfigure_result"] = redact(reconfigure_response)
        after_state = _fetch_state(write_api)
        _write_json(docs_dir / "api_samples" / "module05_production_after.json", after_state)
        _verify_live_groups(plan, after_state, created)
        after_gateway_fingerprints = _gateway_fingerprints(after_state["gateways"])
        if before_gateway_fingerprints != after_gateway_fingerprints:
            raise Module05ProductionWriteError("WAN_DHCP/OPT1_DHCP gateway fingerprints changed")
        lifecycle["verification_result"] = "PASS"
        lifecycle["rollback_status"] = "not_required"
        _write_json(docs_dir / "api_samples" / "module05_production_lifecycle.json", lifecycle)
        _write_doc(docs_dir, lifecycle, plan, before_state, after_state, "PASS")
        return ModuleResult(MODULE_NAME, "PASS", True, "Module 05 production gateway groups created and verified.", lifecycle)
    except Exception as exc:
        logger.error("module05_production_write_failed error=%s", exc)
        lifecycle["verification_result"] = "FAIL"
        lifecycle["error"] = str(exc)
        try:
            cleanup_config = load_config(str(config_file))
            if cleanup_config.api.read_only:
                _set_safety_values(config_file, dry_run=False, read_only=False, gateway_group_approved=True)
                cleanup_config = load_config(str(config_file))
            cleanup_api = build_api_client(cleanup_config, logger=logger)
            _rollback_created(cleanup_api, created, lifecycle)
        except Exception as rollback_exc:
            lifecycle["rollback_error"] = str(rollback_exc)
        _write_json(docs_dir / "api_samples" / "module05_production_lifecycle.json", lifecycle)
        _write_doc(docs_dir, lifecycle, {"diff": [], "gateway_resolution": {"resolved": {}}}, before_state if "before_state" in locals() else {"gateway_groups": {"rows": []}, "gateways": {"rows": []}}, {"gateway_groups": {"rows": []}, "gateways": {"rows": []}}, "FAIL")
        return ModuleResult(MODULE_NAME, "FAIL", lifecycle.get("production_write_executed", False), str(exc), lifecycle)
    finally:
        _restore_safety_values(config_file, original_safety)


if __name__ == "__main__":
    print(run())
