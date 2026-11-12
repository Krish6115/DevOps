from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import ModuleResult, build_context, require_api, verified_endpoint_note


MODULE_NAME = "01_initial_bootstrap"
SYSTEM_STATUS_ENDPOINT = "/api/core/system/status"
INITIAL_SETUP_GET_ENDPOINT = "/api/core/initial_setup/get"


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)

    if context.api_client is None:
        message = "API is not enabled; Module 01 can only validate static configuration until OPNsense API credentials are available."
        logger.warning(message)
        return ModuleResult(MODULE_NAME, "SKIPPED", False, message, {"api_required": True})

    api = require_api(context)
    status = api.get(SYSTEM_STATUS_ENDPOINT)
    context.discovered_state["system_status"] = status
    setup_state = {}
    try:
        setup_state = api.get(INITIAL_SETUP_GET_ENDPOINT)
        context.discovered_state["initial_setup"] = setup_state
    except Exception as exc:
        logger.warning("initial_setup_state_unavailable error=%s", exc)

    message = "OPNsense management/API reachable. Bootstrap writes are intentionally not performed unless a verified live bootstrap plan is approved."
    logger.info("module_complete module=%s status=PASS", MODULE_NAME)
    return ModuleResult(
        MODULE_NAME,
        "PASS",
        False,
        message,
        {
            "verified_endpoints": [verified_endpoint_note(SYSTEM_STATUS_ENDPOINT), verified_endpoint_note(INITIAL_SETUP_GET_ENDPOINT)],
            "initial_setup_state_available": bool(setup_state),
        },
    )


if __name__ == "__main__":
    result = run()
    print(result)
