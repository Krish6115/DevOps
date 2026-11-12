from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def getExistingWatchdogServices():
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_servicewatchdog.php")
    if loginIfRequired():
        getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_servicewatchdog.php")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


tabulardata = fetchData("watchdogservices")
existingServices = getExistingWatchdogServices()
addedServices = 0
for rows in tabulardata:
    sno = rows[0]
    servicename = rows[1]

    if sno != "":
        print ("Sno:"+sno+", Service Name:"+servicename)
        if servicename.lower() in existingServices:
            print("Watchdog service already exists: "+servicename, flush=True)
            continue
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_servicewatchdog_add.php", "svcid")
        availableServices = [option.text for option in driver.find_element(By.ID, "svcid").find_elements(By.TAG_NAME, "option")]
        if servicename not in availableServices:
            print("Watchdog service unavailable, skipping: "+servicename, flush=True)
            continue
        selectByValueById(None, "svcid", servicename, selectBy ="TEXT")
        clickBtn(None, None, "save", "ID", checkForStale =True)
        waitForObjId("Update")
        existingServices += " " + servicename.lower()
        addedServices += 1


if addedServices == 0:
    print("No Watchdog services added; skipping notification update.", flush=True)
else:
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_servicewatchdog.php")
    if loginIfRequired():
        getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_servicewatchdog.php")
    notifyCheckboxes = driver.find_elements(By.XPATH, "//input[starts-with(@id, 'notify')]")
    if len(notifyCheckboxes) == 0:
        print("No Watchdog notification entries found; skipping notification update.", flush=True)
    else:
        for notifyCheckbox in notifyCheckboxes:
            if not notifyCheckbox.is_selected():
                notifyCheckbox.click()

        updateBtns = driver.find_elements(By.ID, "Update")
        if len(updateBtns) > 0:
            clickBtn(None, None, updateBtns[0], "OBJECT", checkForStale =True)
            waitForObjId("Update")
