"""Idempotent pfSense VLAN segmentation workflow.

The module is intentionally disabled unless at least one [vlan_*] section has
enabled=true. VLANs are applied after the existing firewall module so the
segmentation rules are not removed by the legacy policy pass.
"""

from __future__ import annotations

import re
import ipaddress
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait

from libs.a_00_includes_config import (
    LANInterfaceIP,
    LANInterfacePort,
    LANInterfaceSubnetBitCount,
    WANInterfaceIDs,
    WANInterfaceIPs,
    WANInterfaceNames,
    WANInterfaceSubnetBitCounts,
)
from libs.a_00_includes_driver import driver
from libs.a_00_includes_functions import (
    applyChangesBtn,
    clickBtn,
    getUrl,
    loginIfRequired,
)
from libs.vlan_config import (
    FirewallRule,
    VlanConfiguration,
    VlanConfigurationError,
    VlanDefinition,
    load_vlan_configuration,
    validate_vlan_configuration,
)


BASE_URL = "http://" + LANInterfaceIP + ":" + LANInterfacePort
VLAN_LIST_URL = BASE_URL + "/interfaces_vlan.php"
VLAN_EDIT_URL = BASE_URL + "/interfaces_vlan_edit.php"
ASSIGN_URL = BASE_URL + "/interfaces_assign.php"
ASSIGNED_INTERFACE_URL = BASE_URL + "/interfaces.php?if="
DHCP_URL = BASE_URL + "/services_dhcp.php?if="
FIREWALL_EDIT_URL = BASE_URL + "/firewall_rules_edit.php?if="
FIREWALL_LIST_URL = BASE_URL + "/firewall_rules.php?if="
LOGGER = logging.getLogger("pfsense.vlan_segmentation")


def _configure_logging(configuration: VlanConfiguration) -> None:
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


def _navigate(url: str, expected_ids: tuple[str, ...]) -> None:
    """Navigate with the shared login recovery and wait for any stable locator."""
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
            "VLAN page did not render expected controls at " + url + ": " + ", ".join(expected_ids)
        ) from exc


def _first_element(ids: tuple[str, ...], required: bool = True):
    for element_id in ids:
        elements = driver.find_elements(By.ID, element_id)
        if elements:
            return elements[0]
    if required:
        raise NoSuchElementException("None of the expected element IDs exist: " + ", ".join(ids))
    return None


def _fill_first(ids: tuple[str, ...], value: str, required: bool = False) -> bool:
    element = _first_element(ids, required=required)
    if element is None:
        return False
    if element.get_attribute("disabled") is not None:
        try:
            WebDriverWait(driver, 15).until(lambda current_driver: element.get_attribute("disabled") is None)
        except TimeoutException as exc:
            raise RuntimeError("Control remained disabled: " + ", ".join(ids)) from exc
    element.clear()
    element.send_keys(value)
    return True


def _set_checkbox(ids: tuple[str, ...], desired: bool, required: bool = False) -> bool:
    element = _first_element(ids, required=required)
    if element is None:
        return False
    if element.is_selected() != desired:
        element.click()
    return True


def _set_text_or_select(ids: tuple[str, ...], value: str, required: bool = False) -> bool:
    element = _first_element(ids, required=required)
    if element is None:
        return False
    if element.tag_name.lower() == "select":
        return _select_match(ids, value, required=True)
    return _fill_first(ids, value, required=required)


def _select_match(ids: tuple[str, ...], value: str, required: bool = True) -> bool:
    element = _first_element(ids, required=required)
    if element is None:
        return False
    selector = Select(element)
    wanted = value.strip().lower()
    for option in selector.options:
        option_value = option.get_attribute("value") or ""
        if option_value.strip().lower() == wanted or option.text.strip().lower() == wanted:
            selector.select_by_visible_text(option.text)
            return True
        if len(wanted) >= 3 and wanted in option.text.strip().lower():
            selector.select_by_visible_text(option.text)
            return True
    if required:
        raise VlanConfigurationError("Value '" + value + "' is not available in " + ", ".join(ids))
    return False


def _save(apply: bool = True) -> None:
    save = _first_element(("save", "Submit"), required=False)
    if save is None:
        raise NoSuchElementException("No save control was found on the VLAN page")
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
        body = driver.find_element(By.TAG_NAME, "body").text.lower()
        if "error" in body or "invalid" in body or "must be" in body:
            raise RuntimeError("pfSense rejected VLAN form submission: " + driver.find_element(By.TAG_NAME, "body").text[:500]) from exc
        raise RuntimeError("VLAN form submission did not complete within 30 seconds") from exc
    if apply:
        applyChangesBtn(bounded_wait)


def _vlan_rows():
    driver.implicitly_wait(0)
    try:
        rows = driver.find_elements(By.XPATH, "//table[@id='showinfo0']//tbody/tr")
        if rows:
            return rows
        rows = driver.find_elements(By.XPATH, "//table[@id='vlan']//tbody/tr")
        if rows:
            return rows
        return driver.find_elements(By.XPATH, "//table//tbody/tr")
    finally:
        driver.implicitly_wait(30)


def _find_existing_vlan(vlan: VlanDefinition) -> str | None:
    for row in _vlan_rows():
        cells = row.find_elements(By.TAG_NAME, "td")
        text = " ".join(cell.text for cell in cells).lower()
        if str(vlan.vlan_id) not in text or (
            vlan.parent_interface.lower() not in text and vlan.description.lower() not in text
        ):
            continue
        links = row.find_elements(By.XPATH, ".//a[contains(@href, 'interfaces_vlan_edit.php')]")
        if links:
            return links[0].get_attribute("href")
    return None


def _vlan_device(vlan: VlanDefinition, edit_url: str | None = None) -> str:
    for row in _vlan_rows():
        text = row.text.lower()
        if str(vlan.vlan_id) not in text and vlan.description.lower() not in text:
            continue
        match = re.search(r"\b[a-z][a-z0-9_.-]*\." + str(vlan.vlan_id) + r"\b", row.text, re.IGNORECASE)
        if match:
            return match.group(0)
        if vlan.parent_interface.lower() in text and str(vlan.vlan_id) in text:
            return vlan.parent_interface + "." + str(vlan.vlan_id)
    if edit_url:
        target_url = edit_url if edit_url.startswith("http") else BASE_URL + edit_url
        _navigate(target_url, ("tag", "descr"))
        for element_id in ("vlanif", "vlanifname", "device"):
            element = _first_element((element_id,), required=False)
            if element:
                value = element.get_attribute("value") or element.text
                if re.match(r"^[a-z][a-z0-9_.-]*\." + str(vlan.vlan_id) + r"$", value, re.IGNORECASE):
                    return value
    raise RuntimeError("Unable to determine the pfSense VLAN device for " + vlan.section)


def _create_vlan(vlan: VlanDefinition) -> tuple[str, bool]:
    _navigate(VLAN_LIST_URL, ("showinfo0", "act", "id"))
    existing_url = _find_existing_vlan(vlan)
    if existing_url:
        LOGGER.info("vlan_existing section=%s", vlan.section)
        print("VLAN already exists: " + vlan.section)
        return existing_url, False

    _navigate(VLAN_EDIT_URL, ("tag", "descr"))
    _select_match(("if", "parent", "parentif"), vlan.parent_interface)
    _fill_first(("tag", "vlanid"), str(vlan.vlan_id), required=True)
    _fill_first(("descr", "description"), vlan.description, required=True)
    if vlan.mtu is not None:
        _fill_first(("mtu",), str(vlan.mtu))
    if vlan.mss is not None:
        _fill_first(("mss",), str(vlan.mss))
    _save()
    _navigate(VLAN_LIST_URL, ("showinfo0", "act", "id"))
    edit_url = _find_existing_vlan(vlan)
    if not edit_url:
        raise RuntimeError("VLAN save completed but the new VLAN was not found: " + vlan.section)
    LOGGER.info("vlan_created section=%s id=%s", vlan.section, vlan.vlan_id)
    return edit_url, True


def _assigned_interface_for_device(device: str, vlan: VlanDefinition = None) -> str | None:
    driver.implicitly_wait(0)
    try:
        for select_element in driver.find_elements(By.TAG_NAME, "select"):
            select_id = (select_element.get_attribute("id") or select_element.get_attribute("name") or "").lower()
            if not select_id or select_id == "if_add":
                continue
            try:
                selected = Select(select_element).first_selected_option
            except Exception:
                continue
            val = (selected.get_attribute("value") or "").lower()
            txt = selected.text.lower()
            if val == device.lower() or (vlan and vlan.parent_interface.lower() in txt and str(vlan.vlan_id) in txt and "vlan" in txt):
                return select_id
    finally:
        driver.implicitly_wait(30)

    for link in driver.find_elements(By.XPATH, "//a[contains(@href, 'interfaces.php?if=')]"):
        try:
            row = link.find_element(By.XPATH, "ancestor::tr[1]")
        except NoSuchElementException:
            continue
        row_text = row.text.lower()
        if device.lower() in row_text or (vlan and vlan.parent_interface.lower() in row_text and str(vlan.vlan_id) in row_text and "vlan" in row_text):
            match = re.search(r"interfaces\.php\?if=([a-z0-9_]+)", link.get_attribute("href"), re.IGNORECASE)
            if match:
                return match.group(1).lower()
    for row in driver.find_elements(By.XPATH, "//table//tbody/tr"):
        if device.lower() not in row.text.lower():
            continue
        for element_id in re.findall(r"\bopt\d+\b", row.get_attribute("innerHTML") or "", re.IGNORECASE):
            return element_id.lower()
    return None


def _assign_interface(vlan: VlanDefinition, device: str) -> str:
    _navigate(ASSIGN_URL, ("if_add", "wan", "lan", "opt1", "opt2"))
    existing = _assigned_interface_for_device(device, vlan)
    if existing:
        LOGGER.info("interface_existing vlan=%s device=%s interface=%s", vlan.section, device, existing)
        return existing
    add_select = _first_element(("if_add",), required=True)
    selector = Select(add_select)
    wanted = device.lower()
    for option in selector.options:
        option_value = option.get_attribute("value") or ""
        option_text = (option_value + " " + option.text).lower()
        if wanted in option_text or (vlan.parent_interface.lower() in option_text and str(vlan.vlan_id) in option_text and "vlan" in option_text):
            selector.select_by_visible_text(option.text)
            break
    else:
        raise RuntimeError("VLAN device is not available for assignment: " + device)
    clickBtn(
        None,
        None,
        "//button[normalize-space(.)='Add' or @name='add']",
        "XPATH",
        checkForStale=True,
        waitObj=WebDriverWait(driver, 30),
    )
    save = _first_element(("save",), required=False)
    if save:
        _save(apply=False)
    _navigate(ASSIGN_URL, ("if_add", "wan", "lan", "opt1", "opt2"))
    assigned = _assigned_interface_for_device(device, vlan)
    if not assigned:
        raise RuntimeError("Interface assignment could not be verified for " + device)
    LOGGER.info("interface_assigned vlan=%s device=%s interface=%s", vlan.section, device, assigned)
    return assigned


def _configure_interface(vlan: VlanDefinition, interface_id: str) -> None:
    LOGGER.info("interface_configure vlan=%s interface=%s", vlan.section, interface_id)
    _navigate(ASSIGNED_INTERFACE_URL + interface_id, ("descr", "enable"))
    _set_checkbox(("enable",), vlan.enabled)
    _fill_first(("descr",), vlan.interface_name, required=True)
    _select_match(("type",), "staticv4")
    _fill_first(("ipaddr",), vlan.ipv4_address, required=True)
    _select_match(("subnet",), str(vlan.ipv4_subnet_bits))
    if vlan.ipv6_enabled:
        _select_match(("type6",), "staticv6")
        _fill_first(("ipaddrv6",), vlan.ipv6_address, required=True)
        _select_match(("subnetv6",), str(vlan.ipv6_subnet_bits))
    else:
        _select_match(("type6",), "none", required=False)
    if vlan.gateway:
        _set_text_or_select(("gateway", "gateway4"), vlan.gateway)
    if vlan.mtu is not None:
        _fill_first(("mtu",), str(vlan.mtu))
    if vlan.mss is not None:
        _fill_first(("mss",), str(vlan.mss))
    _save()


def _configure_dhcp(vlan: VlanDefinition, interface_id: str) -> None:
    LOGGER.info("dhcp_configure vlan=%s interface=%s enabled=%s", vlan.section, interface_id, vlan.dhcp_enabled)
    _navigate(DHCP_URL + interface_id, ("range_from", "enable"))
    _set_checkbox(("enable",), vlan.dhcp_enabled)
    if vlan.dhcp_enabled:
        _fill_first(("range_from",), vlan.dhcp_start, required=True)
        _fill_first(("range_to",), vlan.dhcp_end, required=True)
        for index, dns in enumerate(vlan.dns_servers[:4], 1):
            _fill_first(("dns" + str(index),), dns)
        _fill_first(("gateway",), vlan.gateway or vlan.ipv4_address)
        if vlan.lease_time is not None:
            _fill_first(("deftime",), str(vlan.lease_time))
            _fill_first(("maxtime",), str(vlan.lease_time))
    _save()


def _select_text_or_value(element_id: str, value: str) -> None:
    element = _first_element((element_id,), required=True)
    selector = Select(element)
    wanted = value.lower()
    for option in selector.options:
        option_value = option.get_attribute("value") or ""
        if option.text.strip().lower() == wanted or option_value.lower() == wanted:
            selector.select_by_visible_text(option.text)
            return
        if wanted and wanted in option.text.strip().lower():
            selector.select_by_visible_text(option.text)
            return
    raise VlanConfigurationError("Firewall value is unavailable: " + value)


def _configure_endpoint(prefix: str, endpoint_type: str, endpoint_value: str, interface_id: str, vlan: VlanDefinition) -> None:
    type_id = prefix + "type"
    value_id = prefix
    mask_id = prefix + "mask"
    normalized_type = endpoint_type.strip().lower()
    normalized_value = endpoint_value.strip()
    vlan_net_names = {
        vlan.interface_name.lower() + " net",
        vlan.description.lower() + " net",
        interface_id.lower() + " net",
    }

    if normalized_type in {"", "any"}:
        _select_text_or_value(type_id, "any")
        return
    if normalized_type == "this firewall":
        _select_text_or_value(type_id, "This Firewall")
        return
    if normalized_type == "network":
        if normalized_value.lower() in vlan_net_names:
            _select_text_or_value(type_id, interface_id)
            return
        try:
            network = ipaddress.ip_network(normalized_value, strict=False)
        except ValueError as exc:
            raise VlanConfigurationError("Invalid firewall network: " + normalized_value) from exc
        _select_text_or_value(type_id, "Network")
        _fill_first((value_id,), str(network.network_address), required=True)
        _select_match((mask_id,), str(network.prefixlen), required=True)
        return
    if normalized_type in {"address", "alias", "address or alias", "single"}:
        _select_text_or_value(type_id, "Address or Alias")
        _fill_first((value_id,), normalized_value, required=True)
        return
    _select_text_or_value(type_id, endpoint_type)
    if normalized_value:
        _fill_first((value_id,), normalized_value)


def _configure_port_range(prefix: str, value: str) -> None:
    if not value:
        return
    if "-" in value:
        begin, end = [part.strip() for part in value.split("-", 1)]
    else:
        begin = end = value.strip()
    _select_match((prefix + "beginport",), "Other", required=False)
    _select_match((prefix + "endport",), "Other", required=False)
    toggle = _first_element(("btn" + prefix + "toggle",), required=False)
    custom_port = _first_element((prefix + "beginport_cust",), required=False)
    if toggle and custom_port and not custom_port.is_displayed():
        toggle.click()
    _fill_first((prefix + "beginport_cust",), begin, required=True)
    _fill_first((prefix + "endport_cust",), end, required=True)


def _add_firewall_rule(rule: FirewallRule, interface_id: str) -> bool:
    _navigate(FIREWALL_LIST_URL + interface_id, ("ruletable",))
    if rule.description.lower() in driver.find_element(By.TAG_NAME, "body").text.lower():
        LOGGER.info("firewall_existing description=%s", rule.description)
        print("Firewall rule already exists: " + rule.description)
        return False
    _navigate(FIREWALL_EDIT_URL + interface_id + "&after=-1", ("type", "interface"))
    _select_text_or_value("type", rule.action)
    _select_text_or_value("interface", interface_id)
    _select_text_or_value("proto", rule.protocol)
    vlan = next(vlan_candidate for vlan_candidate in load_vlan_configuration().vlans if vlan_candidate.section == rule.vlan_section)
    _configure_endpoint("src", rule.source_type, rule.source, interface_id, vlan)
    _configure_port_range("src", rule.source_ports)
    _configure_endpoint("dst", rule.destination_type, rule.destination, interface_id, vlan)
    _configure_port_range("dst", rule.destination_ports)
    advanced = _first_element(("btnadvopts",), required=False)
    if advanced:
        advanced.click()
    if rule.gateway:
        _select_text_or_value("gateway", rule.gateway)
    _fill_first(("descr",), rule.description, required=True)
    _save()
    _navigate(FIREWALL_LIST_URL + interface_id, ("ruletable",))
    if rule.description.lower() not in driver.find_element(By.TAG_NAME, "body").text.lower():
        raise RuntimeError("Firewall rule save did not persist: " + rule.description)
    LOGGER.info("firewall_added description=%s interface=%s", rule.description, interface_id)
    return True


def _rules_for_vlan(configuration: VlanConfiguration, vlan: VlanDefinition) -> list[FirewallRule]:
    rules = [rule for rule in configuration.firewall_rules if rule.enabled and rule.vlan_section == vlan.section]
    default_rules = {name.lower() for name in vlan.default_rules}
    source = vlan.interface_name + " net"
    if "dhcp" in default_rules:
        rules.append(FirewallRule(
            name=vlan.section + "_dhcp",
            vlan_section=vlan.section,
            action="pass",
            protocol="udp",
            source_type="any",
            destination_type="This Firewall",
            destination_ports="67-68",
            description=vlan.interface_name + " - Allow DHCP",
        ))
    if "dns" in default_rules:
        rules.append(FirewallRule(
            name=vlan.section + "_dns",
            vlan_section=vlan.section,
            action="pass",
            protocol="TCP/UDP",
            source_type="network",
            source=source,
            destination_type="This Firewall",
            destination_ports="53",
            description=vlan.interface_name + " - Allow DNS",
        ))
    if "wan" in default_rules:
        for index, blocked_network in enumerate(vlan.blocked_networks, 1):
            rules.insert(0, FirewallRule(
                name=vlan.section + "_block_" + str(index),
                vlan_section=vlan.section,
                action="block",
                protocol="any",
                source_type="network",
                source=source,
                destination_type="network",
                destination=blocked_network,
                description=vlan.interface_name + " - Block " + blocked_network,
            ))
        rules.append(FirewallRule(
            name=vlan.section + "_wan",
            vlan_section=vlan.section,
            action="pass",
            protocol="any",
            source_type="network",
            source=source,
            destination_type="any",
            description=vlan.interface_name + " - Allow Internet",
        ))
    return rules


def _rollback(created_urls: list[str]) -> None:
    """Best-effort rollback of only VLAN objects created during this run."""
    if not created_urls:
        return
    LOGGER.warning("rollback_started count=%s", len(created_urls))
    print("Attempting VLAN rollback for " + str(len(created_urls)) + " newly created VLAN(s).")
    try:
        _navigate(VLAN_LIST_URL, ("showinfo0", "act", "id"))
        for edit_url in created_urls:
            edit_path = edit_url.split("/")[-1]
            links = driver.find_elements(By.XPATH, "//a[contains(@href, '" + edit_path + "')]")
            if not links:
                continue
            row = links[0].find_element(By.XPATH, "ancestor::tr[1]")
            delete_links = row.find_elements(By.XPATH, ".//a[contains(@href, 'act=del') or contains(@href, 'delete')]")
            if delete_links:
                delete_links[0].click()
                try:
                    driver.switch_to.alert.accept()
                except Exception:
                    pass
        applyChangesBtn(WebDriverWait(driver, 30))
    except Exception as rollback_error:
        LOGGER.exception("rollback_failed error=%r", rollback_error)
        print("VLAN rollback failed: " + repr(rollback_error))
    else:
        LOGGER.info("rollback_finished")


def run_vlan_segmentation(configuration: VlanConfiguration) -> dict:
    _configure_logging(configuration)
    created_urls: list[str] = []
    summary = {"configured": 0, "skipped": 0, "firewall_rules": 0, "errors": 0}
    try:
        enabled_vlans = [vlan for vlan in configuration.vlans if vlan.enabled]
        if not enabled_vlans:
            LOGGER.info("validation_skipped no_enabled_vlans=true")
            print("VLAN segmentation disabled: no vlan_* section has enabled=true.")
            return summary
        existing_names = ["LAN", *WANInterfaceIDs, *WANInterfaceNames]
        existing_networks = [LANInterfaceIP + "/" + LANInterfaceSubnetBitCount]
        for address, subnet in zip(WANInterfaceIPs, WANInterfaceSubnetBitCounts):
            if address.lower() != "dhcp" and subnet.lower() != "dhcp":
                existing_networks.append(address + "/" + subnet)
        validate_vlan_configuration(configuration, existing_names, existing_networks)
        LOGGER.info("validation_passed enabled_vlans=%s", len(enabled_vlans))
        interface_ids: dict[str, str] = {}
        for vlan in enabled_vlans:
            edit_url, created = _create_vlan(vlan)
            if created:
                created_urls.append(edit_url)
            _navigate(VLAN_LIST_URL, ("showinfo0", "act", "id"))
            device = _vlan_device(vlan, edit_url)
            interface_id = _assign_interface(vlan, device)
            interface_ids[vlan.section] = interface_id
            _configure_interface(vlan, interface_id)
            _configure_dhcp(vlan, interface_id)
            for rule in _rules_for_vlan(configuration, vlan):
                if _add_firewall_rule(rule, interface_id):
                    summary["firewall_rules"] += 1
            summary["configured"] += 1
            LOGGER.info("vlan_configured section=%s interface=%s", vlan.section, interface_id)
            print("VLAN configured: " + vlan.section + " as " + interface_id)
        applyChangesBtn()
        return summary
    except Exception:
        summary["errors"] += 1
        LOGGER.exception("vlan_run_failed summary=%s", summary)
        if configuration.rollback_on_failure:
            _rollback(created_urls)
        raise


def main() -> dict:
    configuration = load_vlan_configuration()
    return run_vlan_segmentation(configuration)


if __name__ == "__main__":
    main()
else:
    # Numbered automation modules execute during import in composite_run.py.
    main()
