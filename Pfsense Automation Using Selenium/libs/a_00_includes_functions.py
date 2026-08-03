"""
a_00_includes_functions — Shared Selenium helper functions used by all modules.

Provides reusable wrappers for common WebDriver interactions including:
  - Waiting for page elements
  - Clicking buttons and filling text fields
  - Select/dropdown manipulation
  - Navigation helpers
  - Package installation
  - Login and session management
  - Cron job creation
"""

import re
import configparser
import time
import ctypes

from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.support.ui import WebDriverWait

from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *


def Mbox(title, text):
    """Display a Windows message box dialog."""
    return ctypes.windll.user32.MessageBoxW(0, text, title, 0x1000)


def waitForSucessDivAndButton():
    """Wait for the pfSense success alert that contains a submit button."""
    wait.until(ec.visibility_of_element_located((By.XPATH,
        "//div[@class='container static']/div[@class='alert alert-warning clearfix']"
        "/form[1]/button[@class='btn btn-success']"
    )))
    time.sleep(0)


def waitForSucessDiv(waitObj=wait):
    """Wait for a pfSense success alert banner."""
    waitObj.until(ec.visibility_of_element_located((By.XPATH,
        "//div[@class='container static']/div[contains(@class,'alert-success')]"
    )))
    time.sleep(0)


def waitForObjId(id, waitObj=wait):
    """Wait for an element by its ID to become visible."""
    waitObj.until(ec.visibility_of_element_located((By.ID, id)))
    time.sleep(0)


def waitForObjXpath(xpath):
    """Wait for an element by XPath to become visible."""
    wait.until(ec.visibility_of_element_located((By.XPATH, xpath)))
    time.sleep(0)


def keepSessionAlive():
    """Open and immediately close a second browser tab to prevent session timeout."""
    print('Calling another tab to keep the session alive.')
    driver.execute_script(
        'window.open("http://' + LANInterfaceIP + ':' + LANInterfacePort + '","_blank");'
    )
    time.sleep(2)
    windows = driver.window_handles
    driver.switch_to.window(windows[1])
    time.sleep(2)
    driver.close()
    time.sleep(2)
    driver.switch_to.window(windows[0])
    time.sleep(2)


def applyChangesBtn(waitObj=wait):
    """Click the 'Apply Changes' button if it is present on the page."""
    successbtns = driver.find_elements(By.CLASS_NAME, "btn-success")
    if len(successbtns) > 0:
        for successbtn in successbtns:
            button_value = successbtn.get_attribute("value") or ""
            button_text = successbtn.text.strip()
            if button_value == "Apply Changes" or button_text == "Apply Changes":
                successbtn.click()
                time.sleep(1)
                waitObj.until(ec.staleness_of(successbtn))
                waitForSucessDiv(waitObj)
                break


def clickBtn(staleElem, staleElementType, btnElem, btnElementType,
             checkForStale=False, isAlert=False, waitObj=wait):
    """
    Click a button element, optionally waiting for a stale element first.

    Args:
        staleElem: Locator of an element to wait for before clicking.
        staleElementType: 'ID' or 'XPATH'.
        btnElem: Locator or element object of the button to click.
        btnElementType: 'ID', 'XPATH', or 'OBJECT'.
        checkForStale: If True, wait for the button to go stale after click.
        isAlert: If True, accept a JS alert after the click.
        waitObj: WebDriverWait instance to use.
    """
    if staleElem is not None:
        if staleElementType == "ID":
            waitObj.until(ec.visibility_of_element_located((By.ID, staleElem)))
        elif staleElementType == "XPATH":
            waitObj.until(ec.visibility_of_element_located((By.XPATH, staleElem)))
        time.sleep(1)
    if btnElementType == "ID":
        btnObj = driver.find_element(By.ID, btnElem)
    elif btnElementType == "XPATH":
        btnObj = driver.find_element(By.XPATH, btnElem)
    elif btnElementType == "OBJECT":
        btnObj = btnElem
    btnObj.click()
    if isAlert:
        time.sleep(1)
        alert = driver.switch_to.alert
        alert.accept()
    if checkForStale:
        waitObj.until(ec.staleness_of(btnObj))
    time.sleep(0)


def fillText(staleElem, staleElementType, textElementId, txtElementType,
             textElementValue, isAlert=False, waitObj=wait):
    """
    Clear and fill a text input field.

    Args:
        staleElem: Locator of an element to wait for before filling.
        staleElementType: 'ID' or 'XPATH'.
        textElementId: Locator of the text field.
        txtElementType: 'ID' or 'XPATH'.
        textElementValue: Value to type into the field.
        isAlert: If True, accept a JS alert before typing.
        waitObj: WebDriverWait instance to use.
    """
    if staleElem is not None:
        if staleElementType == "ID":
            waitObj.until(ec.visibility_of_element_located((By.ID, staleElem)))
        elif staleElementType == "XPATH":
            waitObj.until(ec.visibility_of_element_located((By.XPATH, staleElem)))
        time.sleep(1)
    if txtElementType == "ID":
        txtFldObj = driver.find_element(By.ID, textElementId)
    elif txtElementType == "XPATH":
        txtFldObj = driver.find_element(By.XPATH, textElementId)
    txtFldObj.clear()
    if isAlert:
        time.sleep(1)
        alert = driver.switch_to.alert
        alert.accept()
    txtFldObj.send_keys(textElementValue)
    time.sleep(0)


def selectByValueById(staleElem, selectElementId, selectElementValObj,
                      deSelectElementValObj=None, selectBy="VALUE",
                      deSelectBy="VALUE", deSelectAll=False):
    """
    Select option(s) in a <select> element by value or visible text.

    Args:
        staleElem: ID of an element to wait for before interacting.
        selectElementId: ID of the <select> element.
        selectElementValObj: Value or list of values to select.
        deSelectElementValObj: Value or list of values to deselect first.
        selectBy: 'VALUE' or 'TEXT'.
        deSelectBy: 'VALUE' or 'TEXT'.
        deSelectAll: If True, deselect all options before selecting.
    """
    if staleElem is not None:
        wait.until(ec.visibility_of_element_located((By.ID, staleElem)))
        time.sleep(1)
    selectFldObj = Select(driver.find_element(By.ID, selectElementId))
    if deSelectAll:
        selectFldObj.deselect_all()
    if deSelectElementValObj is not None:
        if type(deSelectElementValObj) == list:
            for deSelectElementValue in deSelectElementValObj:
                if deSelectBy == "VALUE":
                    selectFldObj.deselect_by_value(deSelectElementValue)
                elif deSelectBy == "TEXT":
                    selectFldObj.deselect_by_visible_text(deSelectElementValue)
        elif type(deSelectElementValObj) == str:
            if deSelectBy == "VALUE":
                selectFldObj.deselect_by_value(deSelectElementValObj)
            elif deSelectBy == "TEXT":
                selectFldObj.deselect_by_visible_text(deSelectElementValObj)
    if type(selectElementValObj) == list:
        for selectElementValue in selectElementValObj:
            if selectBy == "VALUE":
                selectFldObj.select_by_value(selectElementValue)
            elif selectBy == "TEXT":
                selectFldObj.select_by_visible_text(selectElementValue)
    elif type(selectElementValObj) == str:
        if selectBy == "VALUE":
            selectFldObj.select_by_value(selectElementValObj)
        elif selectBy == "TEXT":
            selectFldObj.select_by_visible_text(selectElementValObj)
    time.sleep(0)


getUrlCounter = 1


def getUrl(url):
    """Navigate to a URL and increment the step counter for logging."""
    global getUrlCounter
    print(('-' * 20) + "  " + f'{getUrlCounter:02}' + "  " + ('-' * 20))
    driver.get(url)
    time.sleep(1)
    getUrlCounter += 1


def reboot(port):
    """Trigger a pfSense reboot via the diagnostic page and wait for recovery."""
    print('-' * 40)
    driver.get("http://" + LANInterfaceIP + ":" + port + "/diag_reboot.php")
    time.sleep(1)

    rebootBtn = driver.find_element(By.XPATH, "//button[@type='submit']")
    rebootBtn.click()
    time.sleep(1)

    try:
        alert = driver.switch_to.alert
        alert.accept()
    except Exception:
        pass

    waitReboot = WebDriverWait(driver, 600)
    waitReboot.until(ec.staleness_of(rebootBtn))
    waitReboot.until(ec.visibility_of_element_located((By.ID, "countdown")))
    time.sleep(1)

    countdownSpn = driver.find_element(By.ID, "countdown")
    wait.until(ec.staleness_of(countdownSpn))
    wait.until(ec.visibility_of_element_located((By.ID, "usernamefld")))
    time.sleep(1)

    time.sleep(180)
    driver.get("http://" + LANInterfaceIP + ":" + port)


def loginIfRequired(waitForDashboard=False):
    """Log in to pfSense if the login form is currently visible."""
    if (driver.find_elements(By.ID, "usernamefld")
            and driver.find_elements(By.ID, "passwordfld")
            and driver.find_elements(By.XPATH, "//input[@name='login']")):
        loginToWebGUI(adminUsername, adminPassword, waitForDashboard)
        return True
    return False


def ensureOnPage(url, expected_id):
    """Navigate to a URL and log in if redirected to the login page."""
    getUrl(url)
    if loginIfRequired():
        getUrl(url)
    wait.until(ec.visibility_of_element_located((By.ID, expected_id)))


def installPackage(packageName):
    """Install a pfSense package by searching the package manager."""
    packageNameLower = packageName.lower()
    print("Installing package: " + packageName)

    ensureOnPage(
        "http://" + LANInterfaceIP + ":" + LANInterfacePort + "/pkg_mgr_installed.php",
        "pkgtbl"
    )
    time.sleep(3)
    if packageNameLower in driver.find_element(By.ID, "pkgtbl").text.lower():
        print("Package already installed: " + packageName)
        return

    while True:
        ensureOnPage(
            "http://" + LANInterfaceIP + ":" + LANInterfacePort + "/pkg_mgr.php",
            "searchstr"
        )
        fillText(None, None, "searchstr", "ID", packageName)
        clickBtn(None, None, "btnsearch", "ID")
        time.sleep(1)

        packageInstallXpath = (
            "//table[@id='pkgtable']/tbody/tr[not(contains(@style,'display: none'))]"
            "[translate(normalize-space(td[1]), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz')='"
            + packageNameLower
            + "' or .//a[contains(translate(@href, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'pfsense-pkg-"
            + packageNameLower
            + "')]]//a[contains(@href, 'pkg_mgr_install.php?pkg=')]"
        )
        clickBtn(None, None, packageInstallXpath, "XPATH")
        clickBtn(None, None, "pkgconfirm", "ID", checkForStale=True)

        waitInstall = WebDriverWait(driver, 1800)
        finalDiv = waitInstall.until(lambda currentDriver: (
            currentDriver.find_element(By.ID, "final")
            if currentDriver.find_element(By.ID, "final").is_displayed()
            and (
                "successfully completed" in currentDriver.find_element(By.ID, "final").text.lower()
                or "failed" in currentDriver.find_element(By.ID, "final").text.lower()
            )
            else False
        ))
        finalText = finalDiv.text.lower()
        if "failed" in finalText:
            raise RuntimeError("Package installation failed: " + packageName + " - " + finalDiv.text)
        if "successfully completed" in finalText:
            print("Package installed successfully: " + packageName)
            time.sleep(1)
            break


def loginToWebGUI(username, password, waitForDashboard):
    """Fill in the pfSense login form and submit."""
    fillText(None, None, "usernamefld", "ID", username)
    fillText(None, None, "passwordfld", "ID", password)
    clickBtn(None, None, "//input[@name='login']", "XPATH", checkForStale=True)
    if waitForDashboard:
        waitForObjId("widgets-col1")


def add_cron(minute, hour, mday, month, wday, who, command):
    """Add a cron job entry via the pfSense cron package UI."""
    getUrl("http://" + LANInterfaceIP + ":" + LANInterfacePort + "/packages/cron/cron.php")
    if loginIfRequired():
        getUrl("http://" + LANInterfaceIP + ":" + LANInterfacePort + "/packages/cron/cron.php")
    if command in driver.find_element(By.TAG_NAME, "body").text:
        print("Cron entry already exists: " + command, flush=True)
        return
    ensureOnPage(
        "http://" + LANInterfaceIP + ":" + LANInterfacePort + "/packages/cron/cron_edit.php",
        "minute"
    )
    fillText(None, None, "minute", "ID", minute)
    fillText(None, None, "hour", "ID", hour)
    fillText(None, None, "mday", "ID", mday)
    fillText(None, None, "month", "ID", month)
    fillText(None, None, "wday", "ID", wday)
    fillText(None, None, "who", "ID", who)
    fillText(None, None, "command", "ID", command)
    clickBtn(None, None, "save", "ID", checkForStale=True)
    waitForObjId("showinfo0")
