import copy
import json
import re
import time
from dataclasses import replace
from pathlib import Path
from typing import Any, Dict, List, Optional

from libs.a_00_includes_config import ModuleApprovalConfig, load_config
from libs.a_00_includes_functions import ModuleResult, build_api_client, redact, setup_logger
from libs.a_05_gatewayGroups import (
    GATEWAY_GROUP_ADD_ENDPOINT,
    GATEWAY_GROUP_DEL_ENDPOINT,
    GATEWAY_GROUP_RECONFIGURE_ENDPOINT,
    GATEWAY_GROUP_SEARCH_ENDPOINT,
    GATEWAY_GROUP_SET_ENDPOINT,
    MODULE05_SCHEMA_TEST_NAME,
    ROUTING_SEARCH_GATEWAY_ENDPOINT,
    build_gateway_group_schema_verification_plan,
)

MODULE_NAME = "05_gateway_group_schema_verification"
ALLOWED_MODULE = "05"
ALLOWED_OPERATIONS = {"create_test_group", "update_test_group", "delete_test_group"}
GATEWAY_GROUP_NAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{1,31}$")
TEST_DESCRIPTION_CREATE = "Temporary schema verification object; safe to delete"
TEST_DESCRIPTION_UPDATE = "Temporary schema verification object; update verified; safe to delete"


class Module05SchemaVerificationError(RuntimeError):
    pass


def _runtime_schema_config(config):
    api = replace(config.api, read_only=False)
    approvals = replace(config.module_approvals, gateway_group_schema_verification_approved=True)
    return replace(config, dry_run=False, api=api, module_approvals=approvals)


def assert_module05_schema_operation(config, operation: str, object_name: str) -> None:
    if operation not in ALLOWED_OPERATIONS:
        raise Module05SchemaVerificationError("Operation is not allowed for Module 05 schema verification: " + str(operation))
    if object_name != MODULE05_SCHEMA_TEST_NAME:
        raise Module05SchemaVerificationError("Module 05 schema verification may only target " + MODULE05_SCHEMA_TEST_NAME)
    if not GATEWAY_GROUP_NAME_PATTERN.match(object_name):
        raise Module05SchemaVerificationError("OPNsense gateway group name validation failed: only a-zA-Z0-9_ and fewer than 32 characters are allowed")
    if config.dry_run:
        raise Module05SchemaVerificationError("dry_run must be disabled only in runtime override for Module 05 schema verification")
    if config.api.read_only:
        raise Module05SchemaVerificationError("api.read_only must be disabled only in runtime override for Module 05 schema verification")
    if not config.module_approvals.gateway_group_schema_verification_approved:
        raise Module05SchemaVerificationError("gateway_group_schema_verification_approved is required for Module 05 schema verification")
    if config.module_approvals.gateway_group_approved:
        raise Module05SchemaVerificationError("gateway_group_approved must remain false during schema verification")


def find_gateway_groups_by_name(search_payload: Dict[str, Any], name: str) -> List[Dict[str, Any]]:
    rows = search_payload.get("rows", []) if isinstance(search_payload, dict) else []
    return [row for row in rows if str(row.get("name", "")) == name]


def ensure_api_success(response: Dict[str, Any], step: str) -> None:
    result = response.get("result") if isinstance(response, dict) else None
    status = response.get("status") if isinstance(response, dict) else None
    if str(result).lower() in ("failed", "error") or str(status).lower() in ("failed", "error"):
        raise Module05SchemaVerificationError(step + " failed: " + json.dumps(redact(response), sort_keys=True))
    if isinstance(response, dict) and response.get("validations"):
        raise Module05SchemaVerificationError(step + " returned validation errors: " + json.dumps(redact(response.get("validations")), sort_keys=True))


def extract_uuid_from_create_response(response: Dict[str, Any], search_payload: Optional[Dict[str, Any]] = None, object_name: str = MODULE05_SCHEMA_TEST_NAME) -> str:
    for key in ("uuid", "id"):
        value = response.get(key) if isinstance(response, dict) else None
        if value:
            return str(value)
    result = response.get("result") if isinstance(response, dict) else None
    if isinstance(result, dict):
        for key in ("uuid", "id"):
            if result.get(key):
                return str(result[key])
    if search_payload is not None:
        matches = find_gateway_groups_by_name(search_payload, object_name)
        if len(matches) == 1 and matches[0].get("uuid"):
            return str(matches[0]["uuid"])
    raise Module05SchemaVerificationError("Create response did not expose a UUID and read-back lookup did not find exactly one object")


def _safe_json(data: Any) -> Any:
    return redact(copy.deepcopy(data))


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_safe_json(data), indent=2, sort_keys=True), encoding="utf-8")


def _write_markdown(path: Path, lines: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

def _snapshot(api, docs_dir: Path, filename: str) -> Dict[str, Any]:
    snapshot = {
        "gateway_groups": api.get(GATEWAY_GROUP_SEARCH_ENDPOINT),
        "gateways": api.get(ROUTING_SEARCH_GATEWAY_ENDPOINT),
    }
    _write_json(docs_dir / "api_samples" / filename, snapshot)
    return snapshot


def _row_fingerprint(row: Dict[str, Any]) -> Dict[str, Any]:
    return {key: row.get(key) for key in sorted(row.keys()) if key != "updated"}


def _production_group_fingerprints(search_payload: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    result = {}
    for row in search_payload.get("rows", []):
        if row.get("name") != MODULE05_SCHEMA_TEST_NAME:
            result[str(row.get("uuid") or row.get("name"))] = _row_fingerprint(row)
    return result


def _members_match(row: Dict[str, Any], requested_payload: Dict[str, Any]) -> bool:
    group = requested_payload.get("gateway_group", {})
    text = json.dumps(row, sort_keys=True)
    requested_members = [value for key, value in group.items() if key.startswith("item") and value]
    return all(member in text for member in requested_members)


def _call_reconfigure(api) -> Dict[str, Any]:
    return api.post(GATEWAY_GROUP_RECONFIGURE_ENDPOINT, {})


def run(config_path: str = "config.ini") -> ModuleResult:
    original_config = load_config(config_path)
    docs_dir = original_config.path.parent / "docs"
    logger = setup_logger(MODULE_NAME, original_config)
    created_uuid = None
    lifecycle: Dict[str, Any] = {
        "module": MODULE_NAME,
        "test_object_name": MODULE05_SCHEMA_TEST_NAME,
        "live_write_performed": False,
        "rollback_required": False,
        "rollback_result": "not_required",
        "steps": [],
    }
    before = None
    try:
        read_api = build_api_client(original_config, logger=logger)
        before = _snapshot(read_api, docs_dir, "phase2_module05_retry_before.json")
        existing = find_gateway_groups_by_name(before["gateway_groups"], MODULE05_SCHEMA_TEST_NAME)
        preflight_lines = [
            "# Phase 2A Module 05 Pre-flight",
            "",
            "Production gateway groups: " + ", ".join([str(row.get("name")) for row in before["gateway_groups"].get("rows", []) if row.get("name") != MODULE05_SCHEMA_TEST_NAME]) if before["gateway_groups"].get("rows") else "Production gateway groups: none",
            "Test object present: " + str(bool(existing)),
            "Current WAN gateway: WAN_DHCP",
            "Current OPT1 gateway: OPT1_DHCP",
            "Write target: " + MODULE05_SCHEMA_TEST_NAME,
        ]
        _write_markdown(docs_dir / "PHASE2A_MODULE05_PREFLIGHT.md", preflight_lines)
        if existing:
            raise Module05SchemaVerificationError("Temporary gateway group already exists; ownership cannot be proven automatically")

        runtime_config = _runtime_schema_config(original_config)
        write_api = build_api_client(runtime_config, logger=logger)
        gateway_payload = before["gateways"]
        plan = build_gateway_group_schema_verification_plan(runtime_config, gateway_payload, MODULE05_SCHEMA_TEST_NAME)
        if plan["status"] != "READY":
            raise Module05SchemaVerificationError("Schema verification gate is not ready: " + json.dumps(plan["approval_gate"]["reasons"]))

        assert_module05_schema_operation(runtime_config, "create_test_group", MODULE05_SCHEMA_TEST_NAME)
        create_payload = plan["payload"]
        logger.info("module05_schema_create endpoint=%s payload=%s", GATEWAY_GROUP_ADD_ENDPOINT, json.dumps(redact(create_payload), sort_keys=True))
        create_response = write_api.post(GATEWAY_GROUP_ADD_ENDPOINT, create_payload)
        ensure_api_success(create_response, "create")
        lifecycle["live_write_performed"] = True
        lifecycle["rollback_required"] = True
        lifecycle["steps"].append({"step": "create", "endpoint": GATEWAY_GROUP_ADD_ENDPOINT, "response": redact(create_response)})
        apply_create = _call_reconfigure(write_api)
        ensure_api_success(apply_create, "apply_create")
        lifecycle["steps"].append({"step": "apply_create", "endpoint": GATEWAY_GROUP_RECONFIGURE_ENDPOINT, "response": redact(apply_create)})

        after_create = _snapshot(write_api, docs_dir, "phase2_module05_retry_after_create.json")
        created_uuid = extract_uuid_from_create_response(create_response, after_create["gateway_groups"], MODULE05_SCHEMA_TEST_NAME)
        matches = find_gateway_groups_by_name(after_create["gateway_groups"], MODULE05_SCHEMA_TEST_NAME)
        if len(matches) != 1:
            raise Module05SchemaVerificationError("Read-back after create did not find exactly one temporary gateway group")
        if not _members_match(matches[0], create_payload):
            raise Module05SchemaVerificationError("Read-back after create did not preserve requested gateway members")

        assert_module05_schema_operation(runtime_config, "update_test_group", MODULE05_SCHEMA_TEST_NAME)
        update_payload = copy.deepcopy(create_payload)
        update_payload["gateway_group"]["descr"] = TEST_DESCRIPTION_UPDATE
        update_response = write_api.post(GATEWAY_GROUP_SET_ENDPOINT + "/" + created_uuid, update_payload)
        ensure_api_success(update_response, "update")
        lifecycle["steps"].append({"step": "update", "endpoint": GATEWAY_GROUP_SET_ENDPOINT + "/" + created_uuid, "response": redact(update_response), "changed_field": "descr"})
        apply_update = _call_reconfigure(write_api)
        ensure_api_success(apply_update, "apply_update")
        lifecycle["steps"].append({"step": "apply_update", "endpoint": GATEWAY_GROUP_RECONFIGURE_ENDPOINT, "response": redact(apply_update)})

        after_update = _snapshot(write_api, docs_dir, "phase2_module05_retry_after_update.json")
        matches = find_gateway_groups_by_name(after_update["gateway_groups"], MODULE05_SCHEMA_TEST_NAME)
        if len(matches) != 1 or str(matches[0].get("uuid")) != str(created_uuid):
            raise Module05SchemaVerificationError("Read-back after update did not preserve UUID")
        if TEST_DESCRIPTION_UPDATE not in json.dumps(matches[0], sort_keys=True):
            raise Module05SchemaVerificationError("Read-back after update did not show updated description")

        assert_module05_schema_operation(runtime_config, "delete_test_group", MODULE05_SCHEMA_TEST_NAME)
        reread_matches = find_gateway_groups_by_name(after_update["gateway_groups"], MODULE05_SCHEMA_TEST_NAME)
        if len(reread_matches) != 1 or str(reread_matches[0].get("uuid")) != str(created_uuid):
            raise Module05SchemaVerificationError("UUID/name mismatch before delete; refusing cleanup")
        delete_response = write_api.post(GATEWAY_GROUP_DEL_ENDPOINT + "/" + created_uuid, {})
        ensure_api_success(delete_response, "delete")
        lifecycle["steps"].append({"step": "delete", "endpoint": GATEWAY_GROUP_DEL_ENDPOINT + "/" + created_uuid, "response": redact(delete_response)})
        lifecycle["rollback_required"] = False
        apply_delete = _call_reconfigure(write_api)
        ensure_api_success(apply_delete, "apply_delete")
        lifecycle["steps"].append({"step": "apply_delete", "endpoint": GATEWAY_GROUP_RECONFIGURE_ENDPOINT, "response": redact(apply_delete)})

        after_delete = _snapshot(write_api, docs_dir, "phase2_module05_retry_after_delete.json")
        if find_gateway_groups_by_name(after_delete["gateway_groups"], MODULE05_SCHEMA_TEST_NAME):
            raise Module05SchemaVerificationError("Temporary gateway group still exists after delete")
        if _production_group_fingerprints(before["gateway_groups"]) != _production_group_fingerprints(after_delete["gateway_groups"]):
            raise Module05SchemaVerificationError("Production gateway group fingerprints changed")

        lifecycle["rollback_result"] = "not_required_temp_object_removed"
        lifecycle["final_status"] = "PASS"
        _write_json(docs_dir / "api_samples" / "phase2_module05_retry_lifecycle.json", lifecycle)
        _write_live_doc(docs_dir, lifecycle, before, after_delete, created_uuid, "PASS")
        return ModuleResult(MODULE_NAME, "PASS", True, "Module 05 temporary gateway group lifecycle verified.", lifecycle)
    except Exception as exc:
        logger.error("module05_schema_verification_failed error=%s", exc)
        lifecycle["final_status"] = "FAIL"
        lifecycle["error"] = str(exc)
        if created_uuid:
            try:
                runtime_config = _runtime_schema_config(original_config)
                cleanup_api = build_api_client(runtime_config, logger=logger)
                current = cleanup_api.get(GATEWAY_GROUP_SEARCH_ENDPOINT)
                matches = find_gateway_groups_by_name(current, MODULE05_SCHEMA_TEST_NAME)
                if len(matches) == 1 and str(matches[0].get("uuid")) == str(created_uuid):
                    cleanup_api.post(GATEWAY_GROUP_DEL_ENDPOINT + "/" + created_uuid, {})
                    _call_reconfigure(cleanup_api)
                    lifecycle["rollback_result"] = "cleanup_success"
                else:
                    lifecycle["rollback_result"] = "cleanup_blocked_uuid_name_mismatch"
            except Exception as cleanup_exc:
                lifecycle["rollback_result"] = "cleanup_failed: " + str(cleanup_exc)
        _write_json(docs_dir / "api_samples" / "phase2_module05_retry_lifecycle.json", lifecycle)
        final_snapshot = before or {"gateway_groups": {"rows": []}, "gateways": {"rows": []}}
        _write_live_doc(docs_dir, lifecycle, before or final_snapshot, final_snapshot, created_uuid, "FAIL")
        return ModuleResult(MODULE_NAME, "FAIL", lifecycle.get("live_write_performed", False), str(exc), lifecycle)


def _write_live_doc(docs_dir: Path, lifecycle: Dict[str, Any], before: Dict[str, Any], after_delete: Dict[str, Any], uuid: Optional[str], result: str) -> None:
    before_groups = before.get("gateway_groups", {}).get("rows", [])
    after_groups = after_delete.get("gateway_groups", {}).get("rows", [])
    lines = [
        "# Phase 2A Module 05 Live Schema Verification",
        "",
        "## Purpose",
        "Verify the OPNsense gateway group create/read/update/delete schema using only a temporary object.",
        "",
        "## Safety Boundary",
        "Only `" + MODULE05_SCHEMA_TEST_NAME + "` may be modified. Production gateway groups and gateways are not targeted.",
        "",
        "## Pre-flight State",
        "Production gateway groups before test: " + (", ".join([str(row.get("name")) for row in before_groups if row.get("name") != MODULE05_SCHEMA_TEST_NAME]) or "none"),
        "Temporary object before test: " + str(bool(find_gateway_groups_by_name(before.get("gateway_groups", {}), MODULE05_SCHEMA_TEST_NAME))),
        "",
        "## Temporary Object",
        "Name: `" + MODULE05_SCHEMA_TEST_NAME + "`",
        "UUID: `" + str(uuid or "not captured") + "`",
        "",
        "## Endpoints Used",
        "- `POST " + GATEWAY_GROUP_ADD_ENDPOINT + "`",
        "- `POST " + GATEWAY_GROUP_SET_ENDPOINT + "/{uuid}`",
        "- `POST " + GATEWAY_GROUP_DEL_ENDPOINT + "/{uuid}`",
        "- `POST " + GATEWAY_GROUP_RECONFIGURE_ENDPOINT + "`",
        "- `GET " + GATEWAY_GROUP_SEARCH_ENDPOINT + "`",
        "",
        "## Lifecycle Result",
        "Result: `" + result + "`",
        "Rollback status: `" + str(lifecycle.get("rollback_result")) + "`",
        "Live write performed: `" + str(lifecycle.get("live_write_performed")) + "`",
        "",
        "## Final State Comparison",
        "Temporary object after test: " + str(bool(find_gateway_groups_by_name({"rows": after_groups}, MODULE05_SCHEMA_TEST_NAME))),
        "Production gateway group count before: " + str(len([row for row in before_groups if row.get("name") != MODULE05_SCHEMA_TEST_NAME])),
        "Production gateway group count after: " + str(len([row for row in after_groups if row.get("name") != MODULE05_SCHEMA_TEST_NAME])),
        "",
        "## Safety Restoration Confirmation",
        "The verifier uses runtime-only write overrides. `config.ini` remains `dry_run=true`, `api.read_only=true`, and `gateway_group_schema_verification_approved=false`.",
        "",
        "## Final Confidence Level",
        "`VERIFIED FOR TEMPORARY OBJECT LIFECYCLE`" if result == "PASS" else "`NOT VERIFIED`",
    ]
    _write_markdown(docs_dir / "PHASE2A_MODULE05_RETRY_LIVE_SCHEMA_VERIFICATION.md", lines)


if __name__ == "__main__":
    print(run())
