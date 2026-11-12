import re
import configparser
import time
import ctypes
 
#from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.by import By
#from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as ec
from selenium.common.exceptions import NoSuchWindowException, WebDriverException
 
from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
 
def Mbox(title, text):
    return ctypes.windll.user32.MessageBoxW(0, text, title, 0x1000)
 
def waitForSucessDivAndButton():
    wait.until(ec.visibility_of_element_located((By.XPATH, "//div[@class='container static']/div[@class='alert alert-warning clearfix']/form[1]/button[@class='btn btn-success']")))
    time.sleep(0) # sleep(3)
 
def waitForSucessDiv(waitObj=wait):
    waitObj.until(ec.visibility_of_element_located((By.XPATH, "//div[@class='container static']/div[contains(@class,'alert-success')]")))
    time.sleep(0) # sleep(3)
 
def waitForObjId(id, waitObj =wait):
    waitObj.until(ec.visibility_of_element_located((By.ID, id)))
    time.sleep(0) # sleep(3)
 
def waitForObjXpath(xpath):
    wait.until(ec.visibility_of_element_located((By.XPATH, xpath)))
    time.sleep(0) # sleep(3)
 
def keepSessionAlive():
    print ('Calling another tab to keep the session alive.')
    original_window = driver.current_window_handle
    driver.execute_script('window.open("http://'+LANInterfaceIP+':'+LANInterfacePort+'","_blank");')
    time.sleep(2)
    windows = driver.window_handles
    new_window = [window for window in windows if window != original_window][-1]
    driver.switch_to.window(new_window)
    time.sleep(2)
    driver.close()
    time.sleep(2)
    if original_window in driver.window_handles:
        driver.switch_to.window(original_window)
    elif driver.window_handles:
        driver.switch_to.window(driver.window_handles[0])
    time.sleep(2)
 
def applyChangesBtn(waitObj=wait):
    successbtns = driver.find_elements(By.CLASS_NAME, "btn-success")
    if len(successbtns) > 0:
        for successbtn in successbtns:
            button_value = successbtn.get_attribute("value") or ""
            button_text = successbtn.text.strip()
            if button_value == "Apply Changes" or button_text == "Apply Changes" :
                successbtn.click()
                time.sleep(1)
                waitObj.until(ec.staleness_of(successbtn))
                waitForSucessDiv(waitObj)
                break
 
def clickBtn(staleElem, staleElementType, btnElem, btnElementType, checkForStale =False, isAlert =False, waitObj =wait):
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
    time.sleep(0) # sleep(3)
 
def fillText(staleElem, staleElementType, textElementId, txtElementType, textElementValue, isAlert =False, waitObj =wait):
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
    time.sleep(0) # sleep(3)
 
def selectByValueById(staleElem, selectElementId, selectElementValObj, deSelectElementValObj =None, selectBy ="VALUE", deSelectBy ="VALUE", deSelectAll =False):
    if staleElem is not None:
        wait.until(ec.visibility_of_element_located((By.ID, staleElem)))
        time.sleep(1)
    selectFldObj = Select(driver.find_element(By.ID, selectElementId))
    if deSelectAll == True:
        selectFldObj.deselect_all()
    if deSelectElementValObj is not None:
        if type(deSelectElementValObj) == list:
            for deSelectElementValue in deSelectElementValObj:
                if ( deSelectBy == "VALUE" ):
                    selectFldObj.deselect_by_value(deSelectElementValue)
                elif ( deSelectBy == "TEXT" ):
                    selectFldObj.deselect_by_visible_text(deSelectElementValue)
        elif type(deSelectElementValObj) == str:
            if ( deSelectBy == "VALUE" ):
                selectFldObj.deselect_by_value(deSelectElementValObj)
            elif ( deSelectBy == "TEXT" ):
                selectFldObj.deselect_by_visible_text(deSelectElementValObj)
    if type(selectElementValObj) == list:
        for selectElementValue in selectElementValObj:
            if ( selectBy == "VALUE" ):
                selectFldObj.select_by_value(selectElementValue)
            elif ( selectBy == "TEXT" ):
                selectFldObj.select_by_visible_text(selectElementValue)
    elif type(selectElementValObj) == str:
        if ( selectBy == "VALUE" ):
            selectFldObj.select_by_value(selectElementValObj)
        elif ( selectBy == "TEXT" ):
            selectFldObj.select_by_visible_text(selectElementValObj)
    time.sleep(0) # sleep(3)
 
 
getUrlCounter = 1
def ensureActiveWindow():
    try:
        driver.current_window_handle
        return
    except NoSuchWindowException:
        pass

    windows = driver.window_handles
    if not windows:
        raise
    driver.switch_to.window(windows[0])


def getUrl(url):
    global getUrlCounter
    print ( ('-'*20) + "  " + f'{getUrlCounter:02}' + "  " + ('-'*20) )
    ensureActiveWindow()
    driver.get(url)
    time.sleep(1)
    getUrlCounter += 1
 
 
def reboot(port):
    # Navigate to the Path For reboot system
    print ('-'*40)
    driver.get("http://"+LANInterfaceIP+":"+port+"/diag_reboot.php")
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
    driver.get("http://"+LANInterfaceIP+":"+port)
 
 
def loginIfRequired(waitForDashboard =False):
    ensureActiveWindow()
    if driver.find_elements(By.ID, "usernamefld") and driver.find_elements(By.ID, "passwordfld") and driver.find_elements(By.XPATH, "//input[@name='login']"):
        loginToWebGUI(adminUsername, adminPassword, waitForDashboard)
        return True
    return False


def ensureOnPage(url, expected_id):
    getUrl(url)
    if loginIfRequired():
        getUrl(url)
    wait.until(ec.visibility_of_element_located((By.ID, expected_id)))


def installPackage(packageName):
    packageNameLower = packageName.lower()
    print("Installing package: " + packageName)

    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg_mgr_installed.php", "pkgtbl")
    pkgtbl_elem = driver.find_elements(By.ID, "pkgtbl")
    pkgtbl_text = pkgtbl_elem[0].text.lower() if pkgtbl_elem else ""
    page_source_lower = driver.page_source.lower()
    if packageNameLower in pkgtbl_text or f"xml={packageNameLower}.xml" in page_source_lower:
        print("Package already installed: " + packageName)
        return

    while True:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg_mgr.php", "searchstr")
        fillText(None, None, "searchstr", "ID", packageName)
        clickBtn(None, None, "btnsearch", "ID")
        time.sleep(1)

        packageInstallXpath = (
            "//table[@id='pkgtable']/tbody/tr[not(contains(@style,'display: none'))]"
            "[translate(normalize-space(td[1]), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz')='"
            + packageNameLower +
            "' or .//a[contains(translate(@href, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'pfsense-pkg-"
            + packageNameLower +
            "')]]//a[contains(@href, 'pkg_mgr_install.php?pkg=')]"
        )
        clickBtn(None, None, packageInstallXpath, "XPATH")
        clickBtn(None, None, "pkgconfirm", "ID", checkForStale =True)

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
    fillText(None, None, "usernamefld", "ID", username)
    fillText(None, None, "passwordfld", "ID", password)
    clickBtn(None, None, "//input[@name='login']", "XPATH", checkForStale =True)
    if (waitForDashboard):
        waitForObjId("widgets-col1")
 
def add_cron(minute, hour, mday, month, wday, who, command):
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/packages/cron/cron.php")
    if loginIfRequired():
        getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/packages/cron/cron.php")
    if command in driver.find_element(By.TAG_NAME, "body").text:
        print("Cron entry already exists: "+command, flush=True)
        return
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/packages/cron/cron_edit.php", "minute")
    fillText(None, None, "minute", "ID", minute)
    fillText(None, None, "hour", "ID", hour)
    fillText(None, None, "mday", "ID", mday)
    fillText(None, None, "month", "ID", month)
    fillText(None, None, "wday", "ID", wday)
    fillText(None, None, "who", "ID", who)
    fillText(None, None, "command", "ID", command)
    clickBtn(None, None, "save", "ID", checkForStale =True)
    waitForObjId("showinfo0")
