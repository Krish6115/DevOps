import os

from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *


def setCheckboxState(elementId, shouldBeChecked):
    checkbox = driver.find_element(By.ID, elementId)
    if checkbox.is_selected() != shouldBeChecked:
        driver.execute_script("arguments[0].scrollIntoView(true); arguments[0].click();", checkbox)


def selectRadioByValue(radioName, radioValue):
    radio = driver.find_element(By.XPATH, "//input[@name='" + radioName + "' and @value='" + radioValue + "']")
    if not radio.is_selected():
        driver.execute_script("arguments[0].scrollIntoView(true); arguments[0].click();", radio)


def setSelectValue(elementId, value):
    selectObj = driver.find_element(By.ID, elementId)
    driver.execute_script(
        "arguments[0].value = arguments[1]; arguments[0].dispatchEvent(new Event('change'));",
        selectObj,
        value,
    )


# Navigate to Captive Portal settings
ensureOnPage("http://" + LANInterfaceIP + ":" + LANInterfacePort + "/services_captiveportal.php?zone=" + CaptivePortalZoneName, "enable")
setCheckboxState("enable", True)
selectByValueById(None, "cinterface[]", "lan")
setCheckboxState("logoutwin_enable", True)
selectByValueById(None, "noconcurrentlogins", "multiple")

selectByValueById(None, "auth_method", "radmac")

setCheckboxState("radacct_enable", True)
selectRadioByValue("reauthenticateacct", "stopstartfreeradius")
setCheckboxState("reauthenticate", True)
fillText(None, None, "radmac_secret", "ID", CaptivePortalPassword)

setSelectValue("radmac_format", "ietf")
clickBtn(None, None, "save", "ID", checkForStale=True)

# Navigate to Vouchers
ensureOnPage("http://" + LANInterfaceIP + ":" + LANInterfacePort + "/services_captiveportal_vouchers.php?zone=" + CaptivePortalZoneName, "enable")
setCheckboxState("enable", True)
if len(driver.find_element(By.ID, "publickey").get_attribute("value")) == 0 or len(driver.find_element(By.ID, "privatekey").get_attribute("value")) == 0:
    generateKeysLink = driver.find_element(By.XPATH, "//a[normalize-space()='Generate new keys']")
    driver.execute_script("arguments[0].click();", generateKeysLink)
    WebDriverWait(driver, 60).until(
        lambda currentDriver: len(currentDriver.find_element(By.ID, "publickey").get_attribute("value")) > 0
        and len(currentDriver.find_element(By.ID, "privatekey").get_attribute("value")) > 0
    )
clickBtn(None, None, "save", "ID", checkForStale=True)

# Voucher Rolls
ensureOnPage("http://" + LANInterfaceIP + ":" + LANInterfacePort + "/services_captiveportal_vouchers.php?zone=" + CaptivePortalZoneName, "enable")
if "voucher rolls (60 minutes)" in driver.find_element(By.TAG_NAME, "body").text.lower():
    print("Voucher roll already exists.", flush=True)
else:
    ensureOnPage("http://" + LANInterfaceIP + ":" + LANInterfacePort + "/services_captiveportal_vouchers_edit.php?zone=" + CaptivePortalZoneName, "number")
    fillText(None, None, "number", "ID", "1")
    fillText(None, None, "minutes", "ID", "60")
    fillText(None, None, "count", "ID", "50")
    fillText(None, None, "descr", "ID", "Voucher Rolls (60 Minutes) ")
    clickBtn(None, None, "save", "ID", checkForStale=True)
    WebDriverWait(driver, 60).until(ec.presence_of_element_located((By.ID, "publickey")))

add_cron("0", "0", "*", "*", "*", "root", "/bin/rm /var/log/radacct/datacounter/daily/*-octets-*")
