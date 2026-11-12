from dataclasses import dataclass
from typing import Any, Dict, Iterable, List


SCHEMA_TEST_PREFIX = "__OPNSENSE_AUTOMATION_TEST"
APPROVED_SCHEMA_TEST_NAMES = {"OPN_AUTO_TEST_GW_GROUP"}


@dataclass(frozen=True)
class SchemaGateResult:
    allowed: bool
    reasons: List[str]


def is_temporary_object_name(name: str) -> bool:
    value = str(name or "")
    return value.startswith(SCHEMA_TEST_PREFIX) or value in APPROVED_SCHEMA_TEST_NAMES


def reject_production_name(name: str, production_names: Iterable[str], object_type: str) -> List[Dict[str, Any]]:
    name = str(name or "").strip()
    conflicts = []
    if not is_temporary_object_name(name):
        conflicts.append({
            "type": "temporary_name_required",
            "object_type": object_type,
            "name": name,
            "message": "Schema verification objects must use the __OPNSENSE_AUTOMATION_TEST prefix.",
        })
    production = {str(item).strip().lower() for item in production_names if str(item).strip()}
    if name.lower() in production:
        conflicts.append({
            "type": "production_object_rejected",
            "object_type": object_type,
            "name": name,
            "message": "Schema verification refuses to target an existing configured production object.",
        })
    return conflicts


def build_schema_gate(config, approved: bool, conflicts: List[Dict[str, Any]], gate_name: str) -> Dict[str, Any]:
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not approved:
        reasons.append(gate_name + " is false")
    if conflicts:
        reasons.append("schema verification plan has conflicts")
    return {"allowed": (not config.dry_run) and (not config.api.read_only) and approved and not conflicts, "reasons": reasons}


def rollback_plan(delete_endpoint: str, reconfigure_endpoint: str) -> Dict[str, Any]:
    return {
        "on_create_failure": ["search temporary object", "delete temporary object if UUID exists", "reconfigure"],
        "delete_endpoint": delete_endpoint,
        "reconfigure_endpoint": reconfigure_endpoint,
        "required_final_state": "temporary object absent; production objects unchanged",
    }
