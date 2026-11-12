import time
from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import ModuleResult, build_context, recursive_contains_package, require_api, verified_endpoint_note


MODULE_NAME = "03_install_packages"
FIRMWARE_STATUS_ENDPOINT = "/api/core/firmware/status"
FIRMWARE_DETAILS_ENDPOINT = "/api/core/firmware/details/{package_name}"
FIRMWARE_INFO_ENDPOINT = "/api/core/firmware/info/{package_name}"
FIRMWARE_INSTALL_ENDPOINT = "/api/core/firmware/install/{package_name}"
FIRMWARE_UPGRADESTATUS_ENDPOINT = "/api/core/firmware/upgradestatus"


def _enabled_capabilities(config):
    return [capability for capability in config.packages.values() if capability.enabled]


def _package_rows(payload):
    if isinstance(payload, dict):
        rows = payload.get("package", [])
        return rows if isinstance(rows, list) else []
    return []


def _package_state(payload, package_name):
    target = str(package_name).lower()
    for row in _package_rows(payload):
        if str(row.get("name", "")).lower() == target:
            return {
                "found": True,
                "installed": str(row.get("installed", "0")) in ("1", "true", "True"),
                "configured": str(row.get("configured", "0")) in ("1", "true", "True"),
                "row": row,
            }
    found = recursive_contains_package(payload, package_name)
    return {"found": bool(found), "installed": bool(found), "configured": False, "row": {}}


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    capabilities = _enabled_capabilities(config)

    if not capabilities:
        message = "No OPNsense package capabilities are enabled in config.ini. Nothing to install."
        logger.info(message)
        return ModuleResult(MODULE_NAME, "PASS", False, message, {"packages": []})

    if context.api_client is None:
        message = "API is required for package installation but is not enabled."
        logger.error(message)
        return ModuleResult(MODULE_NAME, "BLOCKED", False, message, {"packages": [cap.package_name for cap in capabilities]})

    api = require_api(context)
    status_payload = api.get(FIRMWARE_STATUS_ENDPOINT)
    results = []
    changed = False

    for capability in capabilities:
        package_name = capability.package_name
        item = {"capability": capability.name, "package_name": package_name, "action": "none", "status": "unknown"}
        if not capability.verified:
            item["status"] = "blocked"
            item["message"] = "Package mapping is not marked verified in config.ini."
            results.append(item)
            logger.error("package_mapping_unverified capability=%s package=%s", capability.name, package_name)
            continue
        info_payload = api.get(FIRMWARE_INFO_ENDPOINT.format(package_name=package_name))
        package_state = _package_state(info_payload, package_name)
        item["package_state"] = package_state
        if package_state["installed"]:
            item["status"] = "installed"
            item["action"] = "noop"
            results.append(item)
            logger.info("package_already_installed capability=%s package=%s", capability.name, package_name)
            continue
        if not package_state["found"]:
            item["status"] = "blocked"
            item["message"] = "Package was not found in the OPNsense firmware catalog."
            results.append(item)
            continue
        if context.dry_run or config.api.read_only or not config.module_approvals.package_install_approved:
            item["status"] = "dry_run"
            item["action"] = "would_install"
            item["available"] = True
            item["message"] = "Package is available and missing; install requires dry_run=false, api.read_only=false, and package_install_approved=true."
            results.append(item)
            continue
        try:
            api.post(FIRMWARE_DETAILS_ENDPOINT.format(package_name=package_name), {})
            item["available"] = True
        except Exception as exc:
            item["status"] = "blocked"
            item["message"] = "Unable to verify package availability: " + str(exc)
            results.append(item)
            logger.error("package_availability_failed capability=%s package=%s error=%s", capability.name, package_name, exc)
            continue
        if not config.module_approvals.package_install_approved:
            item["status"] = "blocked"
            item["message"] = "package_install_approved is false"
            results.append(item)
            continue
        api.post(FIRMWARE_INSTALL_ENDPOINT.format(package_name=package_name), {})
        time.sleep(3)
        for _ in range(30):
            try:
                upgrade_stat = api.get(FIRMWARE_UPGRADESTATUS_ENDPOINT)
                if upgrade_stat.get("status") == "done":
                    break
            except Exception:
                pass
            time.sleep(2)
        after_info = api.get(FIRMWARE_INFO_ENDPOINT.format(package_name=package_name))
        after_state = _package_state(after_info, package_name)
        changed = True
        item["status"] = "installed" if after_state["installed"] else "install_requested"
        item["action"] = "install"
        item["after_state"] = after_state
        results.append(item)
        logger.info("package_install_requested capability=%s package=%s installed_after=%s", capability.name, package_name, after_state["installed"])

    blocked = [item for item in results if item.get("status") == "blocked"]
    if blocked:
        return ModuleResult(MODULE_NAME, "BLOCKED", changed, "One or more package mappings require verification before install.", {"results": results})
    return ModuleResult(
        MODULE_NAME,
        "DRY_RUN" if context.dry_run else "PASS",
        changed,
        "Package capability processing complete.",
        {
            "results": results,
            "verified_endpoints": [
                verified_endpoint_note(FIRMWARE_STATUS_ENDPOINT),
                verified_endpoint_note(FIRMWARE_INFO_ENDPOINT),
                verified_endpoint_note(FIRMWARE_DETAILS_ENDPOINT),
                verified_endpoint_note(FIRMWARE_INSTALL_ENDPOINT),
            ],
        },
    )


if __name__ == "__main__":
    result = run()
    print(result)

