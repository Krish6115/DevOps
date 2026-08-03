"""Idempotent VPN automation for pfSense 2.8.1.

The first production-supported VPN type is OpenVPN peer-to-peer shared key.
This keeps the initial automation safe: it does not require certificate/user
manager changes and it does not create WAN firewall exposure unless explicitly
configured.
"""

from __future__ import annotations

import logging
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from libs.a_00_includes_config import LANInterfaceIP, LANInterfacePort
from libs.vpn_config import VpnConfiguration, VpnDefinition, load_vpn_configuration


BASE_URL = "http://" + LANInterfaceIP + ":" + LANInterfacePort
OPENVPN_SERVER_URL = BASE_URL + "/vpn_openvpn_server.php"
OPENVPN_SERVER_ADD_URL = OPENVPN_SERVER_URL + "?act=new"
OPENVPN_STATUS_URL = BASE_URL + "/status_openvpn.php"
LOGGER = logging.getLogger("pfsense.vpn_automation")

driver = None
By = None
Select = None
WebDriverWait = None
NoSuchElementException = None
StaleElementReferenceException = None
TimeoutException = None
applyChangesBtn = None
getUrl = None
loginIfRequired = None


def _configure_logging(configuration: VpnConfiguration) -> None:
    if LOGGER.handlers:
        return
    log_path = Path(configuration.log_file)
    if not log_path.is_absolute():
        log_path = Path(__file__).resolve().parent.parent / log_path
    log_path.parent.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        log_path,
        maxBytes=configuration.log_max_bytes,
        backupCount=configuration.log_backup_count,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    LOGGER.addHandler(handler)
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False


def _ensure_selenium() -> None:
    global driver, By, Select, WebDriverWait
    global NoSuchElementException, StaleElementReferenceException, TimeoutException
    global applyChangesBtn, getUrl, loginIfRequired

    if driver is not None:
        return
    from selenium.common.exceptions import (  # pylint: disable=import-outside-toplevel
        NoSuchElementException as SeleniumNoSuchElementException,
        StaleElementReferenceException as SeleniumStaleElementReferenceException,
        TimeoutException as SeleniumTimeoutException,
    )
    from selenium.webdriver.common.by import By as SeleniumBy  # pylint: disable=import-outside-toplevel
    from selenium.webdriver.support.ui import Select as SeleniumSelect  # pylint: disable=import-outside-toplevel
    from selenium.webdriver.support.ui import WebDriverWait as SeleniumWebDriverWait  # pylint: disable=import-outside-toplevel

    from libs.a_00_includes_driver import driver as selenium_driver  # pylint: disable=import-outside-toplevel
    from libs.a_00_includes_functions import (  # pylint: disable=import-outside-toplevel
        applyChangesBtn as helper_apply_changes,
        getUrl as helper_get_url,
        loginIfRequired as helper_login_if_required,
    )

    driver = selenium_driver
    By = SeleniumBy
    Select = SeleniumSelect
    WebDriverWait = SeleniumWebDriverWait
    NoSuchElementException = SeleniumNoSuchElementException
    StaleElementReferenceException = SeleniumStaleElementReferenceException
    TimeoutException = SeleniumTimeoutException
    applyChangesBtn = helper_apply_changes
    getUrl = helper_get_url
    loginIfRequired = helper_login_if_required


def _navigate(url: str, expected_ids: tuple[str, ...]) -> None:
    LOGGER.info("page_visit url=%s expected=%s", url, ",".join(expected_ids))
    getUrl(url)

    def ready(current_driver):
        current_driver.implicitly_wait(0)
        try:
            if current_driver.execute_script("return document.readyState") != "complete":
                return False
            if (
                current_driver.find_elements(By.ID, "usernamefld")
                and current_driver.find_elements(By.ID, "passwordfld")
                and current_driver.find_elements(By.XPATH, "//input[@name='login']")
            ):
                return "login"
            if current_driver.find_elements(By.XPATH, "//form[contains(@action, 'index.php')]"):
                return "login"
            if "__openvpn_server_list" in expected_ids:
                return bool(
                    current_driver.find_elements(
                        By.XPATH,
                        "//a[contains(@href, 'vpn_openvpn_server.php?act=new')]",
                    )
                    or "OpenVPN: Servers" in current_driver.title
                )
            if "__openvpn_status" in expected_ids:
                return bool(
                    "Status: OpenVPN" in current_driver.title
                    or "OpenVPN" in current_driver.find_element(By.TAG_NAME, "body").text
                )
            return any(current_driver.find_elements(By.ID, element_id) for element_id in expected_ids)
        except Exception:
            return False
        finally:
            current_driver.implicitly_wait(30)

    try:
        state = WebDriverWait(driver, 60).until(ready)
        if state == "login":
            if loginIfRequired():
                getUrl(url)
                WebDriverWait(driver, 60).until(ready)
    except TimeoutException as exc:
        LOGGER.exception("page_error url=%s expected=%s", url, ",".join(expected_ids))
        raise RuntimeError(
            "VPN page did not render expected controls at " + url + ": " + ", ".join(expected_ids)
        ) from exc


def _first_element(ids: tuple[str, ...], required: bool = True):
    for element_id in ids:
        elements = driver.find_elements(By.ID, element_id)
        if elements:
            return elements[0]
    if required:
        raise NoSuchElementException("None of the expected element IDs exist: " + ", ".join(ids))
    return None


def _field_value(element_id: str) -> str:
    element = _first_element((element_id,), required=False)
    if element is None:
        return ""
    return (element.get_attribute("value") or "").strip()


def _set_checkbox(element_id: str, desired: bool, required: bool = False) -> bool:
    element = _first_element((element_id,), required=required)
    if element is None:
        return False
    if element.is_selected() != desired:
        if element.is_displayed() and element.is_enabled():
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
            element.click()
        else:
            driver.execute_script(
                "arguments[0].checked = arguments[1];"
                "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
                element,
                desired,
            )
        return True
    return False


def _fill_if_changed(element_id: str, value: str, required: bool = False) -> bool:
    element = _first_element((element_id,), required=required)
    if element is None:
        return False
    current_value = (element.get_attribute("value") or "").strip()
    desired_value = value.strip()
    if current_value == desired_value:
        return False
    if element.is_displayed() and element.is_enabled():
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
        element.clear()
        element.send_keys(desired_value)
    else:
        driver.execute_script(
            "arguments[0].value = arguments[1];"
            "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));"
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
            element,
            desired_value,
        )
    return True


def _select_value(element_id: str, value: str, required: bool = True) -> bool:
    element = _first_element((element_id,), required=required)
    if element is None:
        return False
    selector = Select(element)
    wanted = value.strip().lower()
    for option in selector.options:
        option_value = option.get_attribute("value") or ""
        if option_value.strip().lower() == wanted or option.text.strip().lower() == wanted:
            if not option.is_selected():
                selector.select_by_visible_text(option.text)
                return True
            return False
    if required:
        raise RuntimeError("Value '" + value + "' is not available in " + element_id)
    return False


def _select_multiple_values(element_id: str, values: tuple[str, ...], required: bool = False) -> bool:
    element = _first_element((element_id,), required=required)
    if element is None:
        return False
    selector = Select(element)
    wanted = {value.strip().lower() for value in values if value.strip()}
    selected = {
        (option.get_attribute("value") or option.text).strip().lower()
        for option in selector.all_selected_options
    }
    if selected == wanted:
        return False
    selector.deselect_all()
    for wanted_value in wanted:
        matched = False
        for option in selector.options:
            option_value = (option.get_attribute("value") or "").strip().lower()
            option_text = option.text.strip().lower()
            if option_value == wanted_value or option_text == wanted_value:
                selector.select_by_visible_text(option.text)
                matched = True
                break
        if not matched:
            if required:
                raise RuntimeError("Value '" + wanted_value + "' is not available in " + element_id)
            LOGGER.info("vpn_optional_select_unavailable element=%s value=%s", element_id, wanted_value)
            return False
    return True


def _save(apply: bool = True) -> None:
    save = _first_element(("save", "Submit"), required=False)
    if save is None:
        raise NoSuchElementException("No save control was found on the VPN page")
    old_url = driver.current_url
    save.click()
    bounded_wait = WebDriverWait(driver, 30)

    def submission_complete(current_driver):
        if current_driver.current_url != old_url:
            return True
        if current_driver.find_elements(By.XPATH, "//div[contains(@class,'alert-success')]"):
            return True
        try:
            return not save.is_displayed()
        except StaleElementReferenceException:
            return True

    try:
        bounded_wait.until(submission_complete)
    except TimeoutException as exc:
        body = driver.find_element(By.TAG_NAME, "body").text
        lowered = body.lower()
        if "error" in lowered or "invalid" in lowered or "must be" in lowered:
            raise RuntimeError("pfSense rejected VPN form submission: " + body[:500]) from exc
        raise RuntimeError("VPN form submission did not complete within 30 seconds") from exc
    if apply:
        applyChangesBtn(bounded_wait)


def _openvpn_rows():
    driver.implicitly_wait(0)
    try:
        return driver.find_elements(By.XPATH, "//table//tbody/tr")
    finally:
        driver.implicitly_wait(30)


def _find_openvpn_edit_url(vpn: VpnDefinition) -> str | None:
    _navigate(OPENVPN_SERVER_URL, ("__openvpn_server_list",))
    for row in _openvpn_rows():
        if vpn.name.lower() not in row.text.lower():
            continue
        links = row.find_elements(By.XPATH, ".//a[contains(@href, 'vpn_openvpn_server.php') and contains(@href, 'act=edit')]")
        if links:
            return links[0].get_attribute("href")
    return None


def _set_network_list(element_id: str, networks: tuple[str, ...]) -> bool:
    return _fill_if_changed(element_id, ",".join(networks))


def _configure_openvpn_server(vpn: VpnDefinition) -> dict:
    LOGGER.info("vpn_configure name=%s type=%s mode=%s", vpn.name, vpn.vpn_type, vpn.mode)
    edit_url = _find_openvpn_edit_url(vpn)
    _navigate(edit_url or OPENVPN_SERVER_ADD_URL, ("description", "mode", "save"))

    changed = False
    changed = _fill_if_changed("description", vpn.name, required=True) or changed
    changed = _set_checkbox("disable", vpn.disabled) or changed
    changed = _select_value("mode", vpn.mode, required=True) or changed
    changed = _select_value("dev_mode", "tun", required=True) or changed
    changed = _select_value("protocol", vpn.protocol, required=True) or changed
    changed = _select_value("interface", vpn.interface, required=True) or changed
    changed = _fill_if_changed("local_port", str(vpn.local_port), required=True) or changed
    changed = _fill_if_changed("tunnel_network", vpn.tunnel_network, required=True) or changed
    changed = _fill_if_changed("tunnel_networkv6", vpn.tunnel_networkv6) or changed
    changed = _set_network_list("local_network", vpn.local_networks) or changed
    changed = _set_network_list("remote_network", vpn.remote_networks) or changed
    if vpn.max_clients is not None:
        changed = _fill_if_changed("maxclients", str(vpn.max_clients)) or changed
    changed = _select_value("allow_compression", vpn.compression, required=False) or changed
    changed = _select_value("topology", vpn.topology, required=False) or changed
    if vpn.keepalive_interval is not None:
        changed = _fill_if_changed("keepalive_interval", str(vpn.keepalive_interval)) or changed
    if vpn.keepalive_timeout is not None:
        changed = _fill_if_changed("keepalive_timeout", str(vpn.keepalive_timeout)) or changed
    changed = _select_multiple_values("data_ciphers[]", vpn.data_ciphers, required=False) or changed
    changed = _select_value("data_ciphers_fallback", vpn.fallback_cipher, required=False) or changed
    changed = _select_value("digest", vpn.digest, required=False) or changed
    if vpn.dns_domain:
        changed = _set_checkbox("dns_domain_enable", True) or changed
        changed = _fill_if_changed("dns_domain", vpn.dns_domain) or changed
    if vpn.dns_servers:
        changed = _set_checkbox("dns_server_enable", True) or changed
        for index, dns in enumerate(vpn.dns_servers[:4], 1):
            changed = _fill_if_changed("dns_server" + str(index), dns) or changed
    if vpn.use_auto_shared_key:
        changed = _set_checkbox("autokey_enable", True) or changed
    elif vpn.shared_key:
        changed = _set_checkbox("autokey_enable", False) or changed
        changed = _fill_if_changed("shared_key", vpn.shared_key, required=True) or changed

    if changed:
        LOGGER.info("vpn_save name=%s existing=%s", vpn.name, bool(edit_url))
        _save()
    else:
        LOGGER.info("vpn_no_change name=%s", vpn.name)

    verify_url = _find_openvpn_edit_url(vpn)
    if not verify_url:
        raise RuntimeError("OpenVPN server was not found after save: " + vpn.name)
    _navigate(verify_url, ("description", "mode", "save"))
    _verify_openvpn_server(vpn)
    _navigate(OPENVPN_STATUS_URL, ("__openvpn_status",))
    LOGGER.info("vpn_verified name=%s changed=%s", vpn.name, changed)
    return {"name": vpn.name, "type": vpn.vpn_type, "mode": vpn.mode, "changed": changed}


def _verify_openvpn_server(vpn: VpnDefinition) -> None:
    checks = {
        "description": vpn.name,
        "mode": vpn.mode,
        "protocol": vpn.protocol,
        "interface": vpn.interface,
        "local_port": str(vpn.local_port),
        "tunnel_network": vpn.tunnel_network,
        "local_network": ",".join(vpn.local_networks),
        "remote_network": ",".join(vpn.remote_networks),
    }
    for element_id, expected in checks.items():
        if expected and _field_value(element_id) != expected:
            raise RuntimeError(
                "OpenVPN verification failed for "
                + vpn.name
                + ": "
                + element_id
                + "="
                + _field_value(element_id)
                + " expected "
                + expected
            )
    if vpn.disabled != bool(_first_element(("disable",), required=True).is_selected()):
        raise RuntimeError("OpenVPN disabled state verification failed for " + vpn.name)


def run_vpn_automation(configuration: VpnConfiguration) -> dict:
    _configure_logging(configuration)
    start = time.time()
    if not configuration.enabled:
        LOGGER.info("vpn_disabled")
        return {"enabled": False, "configured": 0, "changed": 0, "errors": 0, "results": []}
    enabled_vpns = [vpn for vpn in configuration.vpns if vpn.enabled]
    if not enabled_vpns:
        LOGGER.info("vpn_no_enabled_definitions")
        return {"enabled": True, "configured": 0, "changed": 0, "errors": 0, "results": []}

    _ensure_selenium()
    results = []
    errors = 0
    for vpn in enabled_vpns:
        try:
            if vpn.vpn_type != "openvpn":
                raise RuntimeError("Unsupported VPN type at execution: " + vpn.vpn_type)
            results.append(_configure_openvpn_server(vpn))
        except Exception as exc:
            errors += 1
            LOGGER.exception("vpn_error name=%s error=%s", vpn.name, exc)
            if configuration.rollback_on_failure:
                raise
            results.append({"name": vpn.name, "changed": False, "error": str(exc)})
    summary = {
        "enabled": True,
        "configured": len([result for result in results if "error" not in result]),
        "changed": len([result for result in results if result.get("changed")]),
        "errors": errors,
        "results": results,
        "execution_time_seconds": round(time.time() - start, 2),
    }
    LOGGER.info("vpn_summary %s", summary)
    if errors:
        raise RuntimeError("VPN automation failed for " + str(errors) + " definition(s)")
    return summary


def main() -> dict:
    configuration = load_vpn_configuration()
    return run_vpn_automation(configuration)


if __name__ == "__main__":
    main()
else:
    # Numbered automation modules execute during import in composite_run.py.
    main()
