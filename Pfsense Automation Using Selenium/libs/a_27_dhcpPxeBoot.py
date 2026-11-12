"""Idempotent DHCP/PXE boot configuration workflow for pfSense 2.8.1."""

from __future__ import annotations

import logging
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from libs.a_00_includes_config import LANInterfaceIP, LANInterfacePort
from libs.pxe_config import (
    PxeConfiguration,
    PxeConfigurationError,
    PxeCustomOption,
    PxeEnvironment,
    PxeServerConfiguration,
    load_pxe_configuration,
)


BASE_URL = "http://" + LANInterfaceIP + ":" + LANInterfacePort
DHCP_URL = BASE_URL + "/services_dhcp.php?if="
TFTPD_SETTINGS_URL = BASE_URL + "/pkg_edit.php?xml=tftpd.xml"
TFTPD_FILES_URL = BASE_URL + "/tftp_files.php"
STATUS_SERVICES_URL = BASE_URL + "/status_services.php"
LOGGER = logging.getLogger("pfsense.dhcp_pxe_boot")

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
installPackage = None


def _configure_logging(configuration: PxeConfiguration) -> None:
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
    global applyChangesBtn, getUrl, loginIfRequired, installPackage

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
        installPackage as helper_install_package,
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
    installPackage = helper_install_package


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
            if "__status_services" in expected_ids:
                return bool(
                    "Status: Services" in current_driver.title
                    and "tftpd" in current_driver.find_element(By.TAG_NAME, "body").text.lower()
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
            "DHCP/PXE page did not render expected controls at " + url + ": " + ", ".join(expected_ids)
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


def _set_checkbox(ids: tuple[str, ...], desired: bool, required: bool = False) -> bool:
    element = _first_element(ids, required=required)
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


def _select_match(element_id: str, value: str, required: bool = True) -> bool:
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
        raise PxeConfigurationError("Value '" + value + "' is not available in " + element_id)
    return False


def _show_advanced(button_id: str, expected_id: str) -> None:
    field = _first_element((expected_id,), required=False)
    if field is not None and field.is_displayed():
        return
    button = _first_element((button_id,), required=False)
    if button is not None and button.is_displayed():
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
        button.click()
        WebDriverWait(driver, 15).until(lambda _driver: _first_element((expected_id,), False) is not None)


def _save(apply: bool = True) -> None:
    save = _first_element(("save", "Submit", "submit"), required=False)
    if save is None:
        raise NoSuchElementException("No save control was found on the DHCP/PXE page")
    old_url = driver.current_url
    if save.is_displayed() and save.is_enabled():
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", save)
        save.click()
    else:
        driver.execute_script("arguments[0].click();", save)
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
            raise RuntimeError("pfSense rejected DHCP/PXE form submission: " + body[:500]) from exc
        raise RuntimeError("DHCP/PXE form submission did not complete within 30 seconds") from exc
    if apply:
        applyChangesBtn(bounded_wait)


def _service_row(service_name: str):
    rows = driver.find_elements(
        By.XPATH,
        "//tr[td[normalize-space(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'))='"
        + service_name.lower()
        + "']]",
    )
    return rows[0] if rows else None


def _tftpd_running() -> bool:
    _navigate(STATUS_SERVICES_URL, ("__status_services",))
    return _tftpd_running_on_current_page()


def _tftpd_running_on_current_page() -> bool:
    row = _service_row("tftpd")
    if row is None:
        return False
    text = row.text.lower()
    html = row.get_attribute("outerHTML").lower()
    return "running" in text or "title=\"running\"" in html or "fa-check" in html


def _start_tftpd_service() -> None:
    _navigate(STATUS_SERVICES_URL, ("__status_services",))
    if _tftpd_running():
        LOGGER.info("tftpd_service_running")
        return
    row = _service_row("tftpd")
    if row is None:
        raise RuntimeError("tftpd service is not listed on Status > Services")
    start = row.find_elements(By.ID, "startservice-tftpd")
    if not start:
        raise RuntimeError("tftpd service is not running and no start control is available")
    LOGGER.info("tftpd_service_start")
    start[0].click()
    WebDriverWait(driver, 60).until(lambda _driver: _tftpd_running_on_current_page())


def _upload_boot_files(server: PxeServerConfiguration) -> int:
    uploaded = 0
    for file_name in server.boot_files:
        path = Path(file_name)
        if not path.is_absolute():
            path = Path(__file__).resolve().parent.parent / path
        _navigate(TFTPD_FILES_URL, ("tftpd_fileup", "upload"))
        body_text = driver.find_element(By.TAG_NAME, "body").text
        if path.name in body_text:
            LOGGER.info("tftpd_file_existing file=%s", path.name)
            continue
        LOGGER.info("tftpd_file_upload file=%s", path)
        _first_element(("tftpd_fileup",), required=True).send_keys(str(path))
        _first_element(("upload", "tftpd_upload"), required=True).click()
        WebDriverWait(driver, 60).until(lambda _driver: path.name in _driver.find_element(By.TAG_NAME, "body").text)
        uploaded += 1
    return uploaded


def _configure_tftp_server(server: PxeServerConfiguration) -> dict:
    if not server.enabled:
        LOGGER.info("tftpd_disabled")
        return {"enabled": False, "changed": False, "running": False, "uploaded": 0}
    if server.install_package:
        LOGGER.info("tftpd_install_check package=%s", server.package_name)
        _navigate(STATUS_SERVICES_URL, ("__status_services",))
        if _service_row("tftpd") is not None:
            LOGGER.info("tftpd_already_installed package=%s", server.package_name)
        else:
            installPackage(server.package_name)

    LOGGER.info("tftpd_configure bind_ip=%s", server.bind_ip)
    _navigate(TFTPD_SETTINGS_URL, ("tftpd_enable", "enable", "submit", "tftpd_ip"))
    changed = False
    changed = _set_checkbox(("tftpd_enable", "enable"), True, required=True) or changed
    changed = _fill_if_changed("tftpd_ip", server.bind_ip) or changed
    changed = _set_checkbox(("tftpd_ipv4only",), server.ipv4_only) or changed
    if server.max_block_size is not None:
        changed = _fill_if_changed("tftpd_blocksize", str(server.max_block_size)) or changed
    changed = _set_checkbox(("tftpd_create",), server.write_access) or changed
    changed = _set_checkbox(("tftpd_logging",), server.request_logging) or changed
    if changed:
        LOGGER.info("tftpd_save")
        _save(apply=False)
    else:
        LOGGER.info("tftpd_no_change")

    uploaded = _upload_boot_files(server)
    if server.start_service:
        _start_tftpd_service()
    running = _tftpd_running() if server.verify_service else False
    if server.verify_service and not running:
        raise RuntimeError("tftpd service did not reach running state")

    _navigate(TFTPD_SETTINGS_URL, ("tftpd_enable", "enable", "submit", "tftpd_ip"))
    if not _first_element(("tftpd_enable", "enable"), required=True).is_selected():
        raise RuntimeError("tftpd setting verification failed: service is not enabled")
    if server.bind_ip and _field_value("tftpd_ip") != server.bind_ip:
        raise RuntimeError("tftpd setting verification failed: bind IP mismatch")
    LOGGER.info("tftpd_verified changed=%s running=%s uploaded=%s", changed, running, uploaded)
    return {"enabled": True, "changed": changed, "running": running, "uploaded": uploaded}


def _option_rows() -> list[int]:
    indexes: list[int] = []
    driver.implicitly_wait(0)
    try:
        for element in driver.find_elements(By.XPATH, "//input[starts-with(@id, 'number')]"):
            element_id = element.get_attribute("id") or ""
            suffix = element_id.replace("number", "", 1)
            if suffix.isdigit():
                indexes.append(int(suffix))
    finally:
        driver.implicitly_wait(30)
    return sorted(indexes)


def _find_custom_option(option: PxeCustomOption) -> int | None:
    for index in _option_rows():
        if _field_value("number" + str(index)) == str(option.number):
            return index
    return None


def _ensure_option_row(index: int) -> None:
    while index not in _option_rows():
        add = _first_element(("addrow",), required=True)
        add.click()
        WebDriverWait(driver, 10).until(lambda _driver: index in _option_rows())


def _configure_custom_options(options: tuple[PxeCustomOption, ...]) -> bool:
    if not options:
        return False
    _show_advanced("btnadvopts", "number0")
    changed = False
    for option in options:
        index = _find_custom_option(option)
        if index is None:
            rows = _option_rows()
            index = 0
            for candidate in rows:
                if not _field_value("number" + str(candidate)) and not _field_value("value" + str(candidate)):
                    index = candidate
                    break
            else:
                index = (max(rows) + 1) if rows else 0
                _ensure_option_row(index)
            changed = True
        changed = _fill_if_changed("number" + str(index), str(option.number), required=True) or changed
        changed = _select_match("itemtype" + str(index), option.item_type, required=True) or changed
        changed = _fill_if_changed("value" + str(index), option.value, required=True) or changed
    return changed


def _expected_pairs(environment: PxeEnvironment) -> tuple[tuple[str, str], ...]:
    pairs = [
        ("nextserver", environment.next_server),
        ("filename", environment.boot_filename or environment.bios_filename),
        ("filename32", environment.uefi_32_filename),
        ("filename64", environment.uefi_64_filename),
        ("filename32arm", environment.uefi_32_arm_filename),
        ("filename64arm", environment.uefi_64_arm_filename),
        ("uefihttpboot", environment.http_boot_url),
        ("rootpath", environment.root_path),
        ("tftp", environment.tftp_server),
        ("gateway", environment.gateway),
    ]
    for index, dns in enumerate(environment.dns_servers[:4], 1):
        pairs.append(("dns" + str(index), dns))
    if environment.dhcp_start and environment.dhcp_end:
        pairs.extend((("range_from", environment.dhcp_start), ("range_to", environment.dhcp_end)))
    if environment.lease_time is not None:
        pairs.append(("deftime", str(environment.lease_time)))
    if environment.max_lease_time is not None:
        pairs.append(("maxtime", str(environment.max_lease_time)))
    return tuple((field, value) for field, value in pairs if value)


def _environment_matches(environment: PxeEnvironment) -> bool:
    if environment.dhcp_enabled is not None:
        enable_el = _first_element(("enable",), required=False)
        if enable_el is None or enable_el.is_selected() != environment.dhcp_enabled:
            return False
    if environment.network_boot_enabled:
        netboot = _first_element(("netboot",), required=False)
        if netboot is None or not netboot.is_selected():
            return False
    for field, expected in _expected_pairs(environment):
        if _field_value(field) != expected:
            return False
    for option in environment.custom_options:
        index = _find_custom_option(option)
        if index is None:
            return False
        if _field_value("value" + str(index)) != option.value:
            return False
        itemtype_el = _first_element(("itemtype" + str(index),), required=False)
        if itemtype_el is not None:
            sel = Select(itemtype_el)
            cur_type = (sel.first_selected_option.get_attribute("value") or sel.first_selected_option.text).strip().lower()
            if cur_type != option.item_type.strip().lower():
                return False
    return True


def _configure_environment(environment: PxeEnvironment) -> dict:
    LOGGER.info("pxe_configure section=%s interface=%s", environment.section, environment.interface)
    _navigate(DHCP_URL + environment.interface, ("enable", "save", "if"))
    _show_advanced("btnadvnwkboot", "netboot")
    _show_advanced("btnadvtftp", "tftp")
    _show_advanced("btnadvopts", "number0")

    if _environment_matches(environment):
        LOGGER.info("pxe_existing section=%s interface=%s", environment.section, environment.interface)
        return {"section": environment.section, "interface": environment.interface, "changed": False}

    changed = False
    if environment.dhcp_enabled is not None:
        changed = _set_checkbox(("enable",), environment.dhcp_enabled) or changed
    if environment.dhcp_start and environment.dhcp_end:
        changed = _fill_if_changed("range_from", environment.dhcp_start, required=True) or changed
        changed = _fill_if_changed("range_to", environment.dhcp_end, required=True) or changed
    for index, dns in enumerate(environment.dns_servers[:4], 1):
        changed = _fill_if_changed("dns" + str(index), dns) or changed
    if environment.gateway:
        changed = _fill_if_changed("gateway", environment.gateway) or changed
    if environment.lease_time is not None:
        changed = _fill_if_changed("deftime", str(environment.lease_time)) or changed
    if environment.max_lease_time is not None:
        changed = _fill_if_changed("maxtime", str(environment.max_lease_time)) or changed

    changed = _set_checkbox(("netboot",), environment.network_boot_enabled, required=True) or changed
    if environment.network_boot_enabled:
        changed = _fill_if_changed("nextserver", environment.next_server, required=True) or changed
        changed = _fill_if_changed(
            "filename",
            environment.boot_filename or environment.bios_filename,
            required=True,
        ) or changed
        changed = _fill_if_changed("filename32", environment.uefi_32_filename) or changed
        changed = _fill_if_changed("filename64", environment.uefi_64_filename) or changed
        changed = _fill_if_changed("filename32arm", environment.uefi_32_arm_filename) or changed
        changed = _fill_if_changed("filename64arm", environment.uefi_64_arm_filename) or changed
        changed = _fill_if_changed("uefihttpboot", environment.http_boot_url) or changed
        changed = _fill_if_changed("rootpath", environment.root_path) or changed
    else:
        changed = _fill_if_changed("nextserver", environment.next_server, required=False) or changed
        changed = _fill_if_changed("filename", environment.boot_filename or environment.bios_filename, required=False) or changed
        changed = _fill_if_changed("filename32", environment.uefi_32_filename) or changed
        changed = _fill_if_changed("filename64", environment.uefi_64_filename) or changed
        changed = _fill_if_changed("filename32arm", environment.uefi_32_arm_filename) or changed
        changed = _fill_if_changed("filename64arm", environment.uefi_64_arm_filename) or changed
        changed = _fill_if_changed("uefihttpboot", environment.http_boot_url) or changed
        changed = _fill_if_changed("rootpath", environment.root_path) or changed
    changed = _fill_if_changed("tftp", environment.tftp_server) or changed
    changed = _configure_custom_options(environment.custom_options) or changed

    if changed:
        LOGGER.info("pxe_save section=%s interface=%s", environment.section, environment.interface)
        _save()
    else:
        LOGGER.info("pxe_no_change section=%s interface=%s", environment.section, environment.interface)

    _navigate(DHCP_URL + environment.interface, ("enable", "save", "if"))
    _show_advanced("btnadvnwkboot", "netboot")
    _show_advanced("btnadvtftp", "tftp")
    _show_advanced("btnadvopts", "number0")
    if not _environment_matches(environment):
        raise RuntimeError("DHCP/PXE verification failed for " + environment.section)
    LOGGER.info("pxe_verified section=%s interface=%s changed=%s", environment.section, environment.interface, changed)
    return {"section": environment.section, "interface": environment.interface, "changed": changed}


def run_dhcp_pxe_boot(configuration: PxeConfiguration) -> dict:
    _configure_logging(configuration)
    start = time.time()
    if not configuration.enabled:
        LOGGER.info("pxe_disabled")
        return {"enabled": False, "configured": 0, "changed": 0, "errors": 0, "results": []}
    enabled_environments = [environment for environment in configuration.environments if environment.enabled]
    if not enabled_environments:
        LOGGER.info("pxe_no_enabled_environments")
        return {"enabled": True, "configured": 0, "changed": 0, "errors": 0, "results": []}

    _ensure_selenium()
    server_result = _configure_tftp_server(configuration.server)
    results = []
    errors = 0
    for environment in enabled_environments:
        try:
            results.append(_configure_environment(environment))
        except Exception as exc:
            errors += 1
            LOGGER.exception("pxe_error section=%s error=%s", environment.section, exc)
            if configuration.rollback_on_failure:
                raise
            results.append(
                {
                    "section": environment.section,
                    "interface": environment.interface,
                    "changed": False,
                    "error": str(exc),
                }
            )
    summary = {
        "enabled": True,
        "configured": len([result for result in results if "error" not in result]),
        "changed": len([result for result in results if result.get("changed")]),
        "errors": errors,
        "server": server_result,
        "results": results,
        "execution_time_seconds": round(time.time() - start, 2),
    }
    LOGGER.info("pxe_summary %s", summary)
    if errors:
        raise RuntimeError("DHCP/PXE automation failed for " + str(errors) + " environment(s)")
    return summary


def main() -> dict:
    configuration = load_pxe_configuration()
    return run_dhcp_pxe_boot(configuration)


if __name__ == "__main__":
    main()
else:
    # Numbered automation modules execute during import in composite_run.py.
    main()
