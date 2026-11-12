from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import ModuleResult, build_context, require_api, verified_endpoint_note
from libs.modules21_25_common import approval_gate

MODULE_NAME = "24_dashboard_settings"
SYSTEM_STATUS_ENDPOINT = "/api/core/system/status"


def build_dashboard_plan(config, status_payload):
    conflicts = [] if isinstance(status_payload, dict) else [{"type": "missing_system_status"}]
    return {"status": "NO_OP" if not conflicts else "BLOCKED_SCHEMA", "pfSense_intent": "Verify dashboard reachability and skip pfSense-only cosmetic widget layout changes when unsupported.", "opnsense_equivalent": "OPNsense dashboard is considered reachable when core system status API responds.", "conflicts": conflicts, "api_paths": {"system_status": SYSTEM_STATUS_ENDPOINT}, "rollback_plan": "no configuration writes are required"}


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    context.logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for dashboard reachability check.")
    payload = require_api(context).get(SYSTEM_STATUS_ENDPOINT)
    plan = build_dashboard_plan(config, payload)
    plan["approval_gate"] = approval_gate(config, config.module_approvals.dashboard_approved, plan["conflicts"])
    return ModuleResult(MODULE_NAME, "PASS" if plan["status"] == "NO_OP" else "BLOCKED_SCHEMA", False, "Dashboard reachable; no OPNsense dashboard writes required.", {"plan": plan, "verified_endpoints": [verified_endpoint_note(SYSTEM_STATUS_ENDPOINT)]})

if __name__ == "__main__":
    print(run())
