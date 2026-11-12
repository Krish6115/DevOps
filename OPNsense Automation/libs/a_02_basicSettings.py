import os
import time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from libs.a_00_includes_config import load_config
from libs.a_00_includes_driver import create_driver, get_wait
from libs.a_00_includes_functions import ModuleResult, build_context, require_api, verified_endpoint_note


MODULE_NAME = "02_basic_settings"
INTERFACES_INFO_ENDPOINT = "/api/interfaces/overview/interfaces_info"
ROUTING_GET_ENDPOINT = "/api/routing/settings/get"
ROUTING_SEARCH_GATEWAY_ENDPOINT = "/api/routing/settings/search_gateway"
INTERFACE_SETTINGS_GET_ENDPOINT = "/api/interfaces/settings/get"
INTERFACE_ASSIGNMENT_ADD_ENDPOINT = "/api/interfaces/assignment/add_item"
INTERFACE_ASSIGNMENT_RECONFIGURE_ENDPOINT = "/api/interfaces/assignment/reconfigure"


def _desired_summary(config):
    return {
        "hostname": config.hostname,
        "domain": config.domain,
        "timezone": config.timezone,
        "ipv6_enabled": config.ipv6_enabled,
        "lan": {"id": config.lan_interface_id, "ip": config.lan_ip, "subnet_bits": config.lan_subnet_bits},
        "wan_ids": config.wan.ids,
        "gateway_names": config.gateways.names,
        "dns_servers": config.dns_servers,
        "dhcp": {
            "backend": config.dhcp.backend,
            "interface": config.dhcp.interface,
            "range_start": config.dhcp.range_start,
            "range_end": config.dhcp.range_end,
            "default_lease_time": config.dhcp.default_lease_time,
            "max_lease_time": config.dhcp.max_lease_time,
        },
    }


def _interface_rows(interface_payload):
    if not isinstance(interface_payload, dict):
        return []
    if "rows" in interface_payload:
        return interface_payload.get("rows") or []
    if "interfaces_overview" in interface_payload:
        return interface_payload.get("interfaces_overview", {}).get("data", {}).get("rows", []) or []
    if "data" in interface_payload:
        return interface_payload.get("data", {}).get("rows", []) or []
    return []


def _gateway_rows(gateway_payload):
    if not isinstance(gateway_payload, dict):
        return []
    if "rows" in gateway_payload:
        return gateway_payload.get("rows") or []
    if "gateways" in gateway_payload:
        return gateway_payload.get("gateways", {}).get("data", {}).get("rows", []) or []
    if "data" in gateway_payload:
        return gateway_payload.get("data", {}).get("rows", []) or []
    return []


def _row_identifier(row):
    return str(row.get("identifier") or row.get("interface") or "").lower()


def _row_device(row):
    return str(row.get("device") or row.get("if") or row.get("config", {}).get("if") or "")


def _row_status(row):
    return str(row.get("status") or "").lower()


def build_secondary_wan_desired_state(config):
    plan = config.interface_assignment_plan
    logical = plan.secondary_wan_logical_interface.lower()
    wan_ids = [item.lower() for item in config.wan.ids]
    if logical not in wan_ids and len(wan_ids) > 1:
        logical = wan_ids[1]
    index = wan_ids.index(logical) if logical in wan_ids else 1 if len(wan_ids) > 1 else 0
    gateway_name = config.gateways.names[index] if index < len(config.gateways.names) else ""
    monitor_ip = config.gateways.monitor_ips[index] if index < len(config.gateways.monitor_ips) else ""
    return {
        "business_identity": plan.secondary_wan_business_role,
        "provider": "Airtel" if "airtel" in plan.secondary_wan_business_role.lower() or any("AIRTEL" in item.upper() for item in config.wan.names) else "UNKNOWN",
        "logical_interface": logical,
        "candidate_physical_device": plan.secondary_wan_candidate_device,
        "addressing_mode": config.wan.ips[index].lower() if index < len(config.wan.ips) else "UNKNOWN",
        "address_family": "ipv4",
        "gateway_mode": "dynamic" if index < len(config.gateways.ips) and config.gateways.ips[index].lower() == "dhcp" else "static",
        "desired_gateway_name": gateway_name,
        "runtime_gateway_identity": None,
        "desired_monitor_ip": monitor_ip,
    }


def build_interface_assignment_plan(config, interface_payload, gateway_payload=None):
    desired = build_secondary_wan_desired_state(config)
    rows = _interface_rows(interface_payload)
    by_identifier = {_row_identifier(row): row for row in rows if _row_identifier(row)}
    by_device = {_row_device(row): row for row in rows if _row_device(row)}
    plan = config.interface_assignment_plan
    logical = desired["logical_interface"]
    candidate_device = desired["candidate_physical_device"]
    checks = []
    conflicts = []
    warnings = []

    def add_check(name, status, detail):
        item = {"check": name, "status": status, "detail": detail}
        checks.append(item)
        if status in ("CONFLICT", "BLOCK"):
            conflicts.append(item)
        if status == "WARNING":
            warnings.append(item)

    wan_row = by_identifier.get("wan")
    lan_row = by_identifier.get(config.lan_interface_id.lower())
    candidate_row = by_device.get(candidate_device)
    logical_row = by_identifier.get(logical)

    if wan_row and _row_device(wan_row) == plan.expected_wan_device:
        add_check("wan_mapping", "PASS", "wan maps to " + plan.expected_wan_device)
    else:
        add_check("wan_mapping", "BLOCK", "wan does not map to expected device " + plan.expected_wan_device)

    if lan_row and _row_device(lan_row) == plan.expected_lan_device:
        add_check("lan_mapping", "PASS", config.lan_interface_id.lower() + " maps to " + plan.expected_lan_device)
    else:
        add_check("lan_mapping", "BLOCK", config.lan_interface_id.lower() + " does not map to expected device " + plan.expected_lan_device)

    if candidate_row:
        add_check("candidate_device_present", "PASS", candidate_device + " exists")
        if _row_status(candidate_row) == "up":
            add_check("candidate_device_status", "PASS", candidate_device + " is up")
        else:
            add_check("candidate_device_status", "WARNING", candidate_device + " status is " + (_row_status(candidate_row) or "unknown"))
    else:
        add_check("candidate_device_present", "BLOCK", candidate_device + " was not found")

    if logical_row:
        if _row_device(logical_row) == candidate_device:
            add_check("logical_interface_mapping", "PASS", logical + " already maps to " + candidate_device)
        else:
            add_check("logical_interface_mapping", "CONFLICT", logical + " maps to " + _row_device(logical_row) + " instead of " + candidate_device)
    else:
        add_check("logical_interface_mapping", "PASS", logical + " is not currently assigned")

    if candidate_row:
        assigned_to = _row_identifier(candidate_row)
        if assigned_to and assigned_to != logical:
            add_check("candidate_device_assignment", "CONFLICT", candidate_device + " is already assigned to " + assigned_to)
        elif assigned_to == logical:
            add_check("candidate_device_assignment", "PASS", candidate_device + " is already assigned to " + logical)
        else:
            add_check("candidate_device_assignment", "PASS", candidate_device + " is unassigned")

    gateway_status = build_secondary_gateway_discovery_plan(config, gateway_payload, desired) if gateway_payload is not None else {"status": "PENDING_INTERFACE_ASSIGNMENT", "candidates": []}
    assignment_required = logical_row is None and candidate_row is not None and not _row_identifier(candidate_row)
    already_configured = logical_row is not None and _row_device(logical_row) == candidate_device

    if conflicts:
        status = "BLOCKED"
    elif already_configured:
        status = "ALREADY_CONFIGURED"
    elif assignment_required:
        status = "READY_FOR_APPROVAL"
    else:
        status = "BLOCKED"

    write_allowed = is_interface_assignment_write_allowed(config, status)
    return {
        "status": status,
        "desired_state": desired,
        "current_state": {
            "interfaces": [
                {
                    "identifier": _row_identifier(row),
                    "device": _row_device(row),
                    "description": row.get("description", ""),
                    "status": row.get("status", ""),
                    "enabled": row.get("enabled"),
                    "link_type": row.get("link_type"),
                    "assigned": bool(_row_identifier(row)),
                }
                for row in rows
            ]
        },
        "preflight_checks": checks,
        "conflicts": conflicts,
        "warnings": warnings,
        "diff": {
            "assignment_required": assignment_required,
            "proposed_change": "assign " + candidate_device + " as " + logical if assignment_required else "none",
            "no_change": ["wan", config.lan_interface_id.lower()],
        },
        "gateway_discovery": gateway_status,
        "approval_gate": write_allowed,
        "api_write_paths": {
            "interface_assignment": INTERFACE_ASSIGNMENT_ADD_ENDPOINT,
            "interface_reconfigure": INTERFACE_ASSIGNMENT_RECONFIGURE_ENDPOINT,
            "interface_assignment_payload": "{interface: {if: <device>, descr: <description>}}",
            "gateway_monitor_ip": "UNVERIFIED",
            "gateway_group": "UNVERIFIED",
        },
    }


def build_secondary_gateway_discovery_plan(config, gateway_payload, desired_state=None):
    desired_state = desired_state or build_secondary_wan_desired_state(config)
    logical = desired_state["logical_interface"]
    rows = _gateway_rows(gateway_payload)
    candidates = []
    for row in rows:
        if str(row.get("interface", "")).lower() == logical and str(row.get("ipprotocol", "inet")).lower() == "inet":
            candidates.append({
                "name": row.get("name"),
                "uuid": row.get("uuid"),
                "interface": row.get("interface"),
                "gateway": row.get("gateway"),
                "dynamic": row.get("dynamic"),
                "status": row.get("status"),
            })
    if len(candidates) == 1:
        status = "FOUND"
    elif len(candidates) > 1:
        status = "AMBIGUOUS"
    else:
        status = "NOT_DISCOVERED"
    return {
        "business_gateway_identity": desired_state["business_identity"] + "_ipv4",
        "desired_legacy_gateway_name": desired_state["desired_gateway_name"],
        "status": status,
        "candidates": candidates,
    }


def is_interface_assignment_write_allowed(config, plan_status):
    reasons = []
    if config.dry_run:
        reasons.append("dry_run is enabled")
    if config.api.read_only:
        reasons.append("api.read_only is enabled")
    if not config.interface_assignment_plan.interface_assignment_approved:
        reasons.append("interface_assignment_approved is false")
    if plan_status not in ("READY_FOR_APPROVAL", "ALREADY_CONFIGURED"):
        reasons.append("preflight status is " + plan_status)
    return {"allowed": len(reasons) == 0, "reasons": reasons}


def _secondary_wan_display_name(config, desired_state):
    logical = desired_state["logical_interface"]
    wan_ids = [item.lower() for item in config.wan.ids]
    if logical in wan_ids:
        index = wan_ids.index(logical)
        if index < len(config.wan.names):
            return config.wan.names[index]
    return desired_state["business_identity"]


def _read_module02_state(api):
    discovered = {}
    discovered["interfaces"] = api.get(INTERFACES_INFO_ENDPOINT)
    discovered["routing"] = api.get(ROUTING_GET_ENDPOINT)
    discovered["gateways"] = api.get(ROUTING_SEARCH_GATEWAY_ENDPOINT)
    discovered["interface_settings"] = api.get(INTERFACE_SETTINGS_GET_ENDPOINT)
    return discovered


def _find_interface_row(interface_payload, identifier):
    identifier = str(identifier or "").lower()
    for row in _interface_rows(interface_payload):
        if _row_identifier(row) == identifier:
            return row
    return None


def _needs_secondary_interface_gui_config(config, interface_payload, desired_state):
    row = _find_interface_row(interface_payload, desired_state["logical_interface"])
    if not row:
        return True
    if row.get("enabled") is not True:
        return True
    if str(row.get("link_type") or "").lower() != desired_state["addressing_mode"]:
        return True
    config_data = row.get("config", {}) if isinstance(row.get("config"), dict) else {}
    if str(config_data.get("ipaddr") or "").lower() != desired_state["addressing_mode"]:
        return True
    return False


def _gui_credentials():
    username = os.environ.get("OPNSENSE_WEBGUI_USERNAME", "root")
    password = os.environ.get("OPNSENSE_WEBGUI_PASSWORD", "")
    if not password:
        raise RuntimeError("OPNSENSE_WEBGUI_PASSWORD is required for Selenium GUI fallback")
    return username, password


def _login_if_required(driver, wait, config, logger, requested_url):
    if not driver.find_elements(By.ID, "usernamefld"):
        return False
    username, password = _gui_credentials()
    logger.info("selenium_login_required url=%s username=%s", requested_url, username)
    driver.find_element(By.ID, "usernamefld").clear()
    driver.find_element(By.ID, "usernamefld").send_keys(username)
    driver.find_element(By.ID, "passwordfld").clear()
    driver.find_element(By.ID, "passwordfld").send_keys(password)
    buttons = driver.find_elements(By.CSS_SELECTOR, "button[type='submit'], input[type='submit']")
    if not buttons:
        raise RuntimeError("Unable to locate OPNsense login submit button")
    buttons[0].click()
    wait.until(lambda d: not d.find_elements(By.ID, "usernamefld"))
    driver.get(requested_url)
    return True


def _set_checkbox(element, desired):
    if element.is_selected() != desired:
        driver = element.parent
        driver.execute_script(
            "arguments[0].checked = arguments[1];"
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
            element,
            bool(desired),
        )
        return True
    return False


def _set_text(element, value):
    current = element.get_attribute("value") or ""
    if current != value:
        element.clear()
        element.send_keys(value)
        return True
    return False


def _select_value(select_element, value):
    current = select_element.get_attribute("value") or ""
    if current != value:
        driver = select_element.parent
        driver.execute_script(
            "arguments[0].value = arguments[1];"
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));"
            "if (window.jQuery && window.jQuery(arguments[0]).selectpicker) {"
            "  window.jQuery(arguments[0]).selectpicker('refresh');"
            "}",
            select_element,
            value,
        )
        return True
    return False


def _click_apply_changes_if_present(driver, logger):
    candidates = driver.find_elements(By.XPATH, "//button[contains(normalize-space(.), 'Apply') or contains(normalize-space(.), 'Apply changes')] | //input[contains(@value, 'Apply')]")
    visible = [item for item in candidates if item.is_displayed() and item.is_enabled()]
    if not visible:
        return False
    visible[0].click()
    logger.info("selenium_apply_changes_clicked")
    time.sleep(3)
    return True


def configure_secondary_wan_interface_via_gui(config, context, desired_state):
    logger = context.logger
    if not config.selenium.enabled:
        return {"changed": False, "status": "SKIPPED", "message": "Selenium is disabled; GUI fallback cannot configure interface"}
    if desired_state["addressing_mode"] != "dhcp":
        return {"changed": False, "status": "SKIPPED", "message": "GUI fallback currently handles DHCP secondary WAN only"}

    driver = create_driver(config)
    wait = get_wait(config)
    logical = desired_state["logical_interface"]
    url = config.management_base_url.rstrip("/") + "/interfaces.php?if=" + logical
    logger.info("selenium_open_interface_page url=%s", url)
    driver.get(url)
    _login_if_required(driver, wait, config, logger, url)
    wait.until(EC.presence_of_element_located((By.ID, "enable")))
    if "interfaces.php" not in driver.current_url:
        raise RuntimeError("Unexpected page while configuring interface: " + driver.current_url)

    changed = False
    changed = _set_checkbox(driver.find_element(By.ID, "enable"), True) or changed
    changed = _set_text(driver.find_element(By.ID, "descr"), _secondary_wan_display_name(config, desired_state)) or changed
    changed = _select_value(driver.find_element(By.ID, "type"), "dhcp") or changed
    if not config.ipv6_enabled and driver.find_elements(By.ID, "type6"):
        changed = _select_value(driver.find_element(By.ID, "type6"), "none") or changed
    if driver.find_elements(By.ID, "gateway_interface"):
        changed = _set_checkbox(driver.find_element(By.ID, "gateway_interface"), True) or changed

    if not changed:
        logger.info("secondary_wan_gui_config_noop interface=%s", logical)
        return {"changed": False, "status": "NOOP", "message": logical + " interface already matched desired GUI state"}

    logger.info("secondary_wan_gui_config_save interface=%s mode=dhcp", logical)
    driver.find_element(By.ID, "save").click()
    try:
        wait.until(lambda d: d.find_elements(By.CLASS_NAME, "alert-success") or d.find_elements(By.CLASS_NAME, "alert-warning") or d.find_elements(By.XPATH, "//button[contains(normalize-space(.), 'Apply') or contains(normalize-space(.), 'Apply changes')]"))
    except TimeoutException:
        logger.warning("secondary_wan_gui_save_no_banner interface=%s url=%s title=%s", logical, driver.current_url, driver.title)
    applied = _click_apply_changes_if_present(driver, logger)
    return {"changed": True, "status": "PASS", "message": logical + " interface configured through GUI", "applied": applied, "url": driver.current_url}


def apply_interface_assignment_if_approved(config, context, assignment_plan):
    api = require_api(context)
    logger = context.logger
    gate = assignment_plan["approval_gate"]
    if not gate["allowed"]:
        return {"changed": False, "status": "BLOCKED", "message": "Interface assignment write blocked by approval gate", "reasons": gate["reasons"]}
    if assignment_plan["status"] not in ("READY_FOR_APPROVAL", "ALREADY_CONFIGURED"):
        return {"changed": False, "status": "BLOCKED", "message": "Preflight status is not writable: " + assignment_plan["status"]}

    desired = assignment_plan["desired_state"]
    add_result = None
    reconfigure_result = None
    changed = False
    if assignment_plan["status"] == "READY_FOR_APPROVAL":
        payload = {
            "interface": {
                "if": desired["candidate_physical_device"],
                "descr": _secondary_wan_display_name(config, desired),
            }
        }
        logger.info("interface_assignment_write endpoint=%s payload_device=%s payload_descr=%s", INTERFACE_ASSIGNMENT_ADD_ENDPOINT, payload["interface"]["if"], payload["interface"]["descr"])
        add_result = api.post(INTERFACE_ASSIGNMENT_ADD_ENDPOINT, payload)
        logger.info("interface_assignment_add_result result=%s", add_result)
        reconfigure_result = api.post(INTERFACE_ASSIGNMENT_RECONFIGURE_ENDPOINT, {})
        logger.info("interface_assignment_reconfigure_result result=%s", reconfigure_result)
        changed = True

    after_assignment = _read_module02_state(api)
    verify_plan = build_interface_assignment_plan(config, after_assignment["interfaces"], after_assignment["gateways"])
    context.discovered_state[MODULE_NAME + "_after_assignment"] = after_assignment
    context.validation_results[MODULE_NAME]["post_write_interface_assignment_plan"] = verify_plan
    if verify_plan["status"] not in ("ALREADY_CONFIGURED", "READY_FOR_APPROVAL") or verify_plan["diff"].get("assignment_required"):
        return {"changed": changed, "status": "VERIFY_FAILED", "message": "Interface assignment write completed but read-back verification failed", "result": add_result, "reconfigure": reconfigure_result, "verification": verify_plan}

    gui_result = {"changed": False, "status": "NOOP", "message": "Secondary interface GUI configuration not required"}
    if _needs_secondary_interface_gui_config(config, after_assignment["interfaces"], desired):
        gui_result = configure_secondary_wan_interface_via_gui(config, context, desired)
        changed = changed or gui_result.get("changed", False)
        if gui_result["status"] not in ("PASS", "NOOP"):
            return {"changed": changed, "status": gui_result["status"], "message": gui_result["message"], "result": add_result, "reconfigure": reconfigure_result, "verification": verify_plan, "gui_result": gui_result}

    after_gui = _read_module02_state(api)
    opt_row = _find_interface_row(after_gui["interfaces"], desired["logical_interface"])
    context.discovered_state[MODULE_NAME + "_after_gui"] = after_gui
    if _needs_secondary_interface_gui_config(config, after_gui["interfaces"], desired):
        return {"changed": changed, "status": "VERIFY_FAILED", "message": "Secondary interface GUI configuration did not persist", "result": add_result, "reconfigure": reconfigure_result, "verification": verify_plan, "gui_result": gui_result, "opt1": opt_row}

    return {"changed": changed, "status": "PASS", "message": "Interface assignment and secondary WAN DHCP configuration verified", "result": add_result, "reconfigure": reconfigure_result, "verification": verify_plan, "gui_result": gui_result, "opt1": opt_row}


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    logger = context.logger
    logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    desired = _desired_summary(config)
    context.validation_results[MODULE_NAME] = {"desired_state": desired}

    if context.api_client is None:
        message = "API is not enabled; Module 02 validated configuration only and did not perform OPNsense changes."
        logger.warning(message)
        return ModuleResult(MODULE_NAME, "SKIPPED", False, message, {"desired_state": desired})

    api = require_api(context)
    discovered = _read_module02_state(api)
    context.discovered_state[MODULE_NAME] = discovered
    assignment_plan = build_interface_assignment_plan(config, discovered["interfaces"], discovered["gateways"])
    context.validation_results[MODULE_NAME]["interface_assignment_plan"] = assignment_plan

    if context.dry_run:
        message = "Dry run complete. Module 02 discovered OPNsense state and prepared desired baseline without applying changes."
        logger.info("module_complete module=%s status=DRY_RUN", MODULE_NAME)
        return ModuleResult(
            MODULE_NAME,
            "DRY_RUN",
            False,
            message,
            {
                "desired_state": desired,
                "verified_endpoints": [
                    verified_endpoint_note(INTERFACES_INFO_ENDPOINT),
                    verified_endpoint_note(ROUTING_GET_ENDPOINT),
                    verified_endpoint_note(ROUTING_SEARCH_GATEWAY_ENDPOINT),
                    verified_endpoint_note(INTERFACE_SETTINGS_GET_ENDPOINT),
                ],
                "interface_assignment_plan": assignment_plan,
                "unverified_writes": [
                    "system/admin settings set/apply",
                    "gateway create/update writes",
                    "DHCP backend-specific lease writes",
                    "WebGUI protocol/port writes",
                ],
            },
        )

    assignment_result = apply_interface_assignment_if_approved(config, context, assignment_plan)
    if assignment_result["status"] != "PASS":
        message = assignment_result["message"]
        logger.error(message)
        return ModuleResult(MODULE_NAME, assignment_result["status"], assignment_result.get("changed", False), message, {"desired_state": desired, "interface_assignment_plan": assignment_plan, "assignment_result": assignment_result, "discovered_state_keys": list(discovered.keys())})
    message = "Module 02 controlled interface assignment and secondary WAN DHCP configuration completed and verified. Other basic setting writes remain out of scope."
    logger.info("module_complete module=%s status=PASS", MODULE_NAME)
    return ModuleResult(MODULE_NAME, "PASS", assignment_result.get("changed", False), message, {"desired_state": desired, "interface_assignment_plan": assignment_plan, "assignment_result": assignment_result})


if __name__ == "__main__":
    result = run()
    print(result)



