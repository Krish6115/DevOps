from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *


def setCheckboxState(elementId, shouldBeChecked):
    checkbox = driver.find_element(By.ID, elementId)
    if checkbox.is_selected() != shouldBeChecked:
        checkbox.click()


getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pfblockerng/pfblockerng_general.php") # Navigate to pfBlockerNG General
loginIfRequired()
if len(driver.find_elements(By.ID, "enable_cb")) > 0:
    setCheckboxState("enable_cb", True)
    if len(driver.find_elements(By.ID, "inbound_interface[]")) > 0:
        selectByValueById(None, "inbound_interface[]", "lan", deSelectAll =True)
    else:
        print("pfBlockerNG inbound interface selector unavailable; skipping.", flush=True)
    if len(driver.find_elements(By.ID, "outbound_interface[]")) > 0:
        selectByValueById(None, "outbound_interface[]", [WANInterfaceID.lower() for WANInterfaceID in WANInterfaceIDs], deSelectAll =True)
    else:
        print("pfBlockerNG outbound interface selector unavailable; skipping.", flush=True)
    if len(driver.find_elements(By.ID, "killstates")) > 0:
        setCheckboxState("killstates", True)
    if len(driver.find_elements(By.ID, "submit")) > 0:
        clickBtn(None, None, "submit", "ID", checkForStale =True)
    else:
        print("pfBlockerNG general save button unavailable; skipping general page save.", flush=True)
else:
    print("pfBlockerNG general form is not available; continuing with DNSBL/update pages.", flush=True)

ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pfblockerng/pfblockerng_dnsbl.php", "pfb_dnsbl")
setCheckboxState("pfb_dnsbl", True)
setCheckboxState("pfb_tld", True)
selectByValueById(None, "action", "Deny_Both")
clickBtn(None, None, "save", "ID", checkForStale =True)

getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pfblockerng/pfblockerng_category.php?type=dnsbl")
loginIfRequired()
try:
    WebDriverWait(driver, 30).until(ec.visibility_of_element_located((By.ID, "action-0")))
    selectByValueById(None, "action-0", "unbound")
    if len(driver.find_elements(By.ID, "cron-0")) > 0:
        selectByValueById(None, "cron-0", "01hour")
    clickBtn(None, None, "btnsave", "ID", checkForStale =True)
except Exception:
    print("pfBlockerNG DNSBL category editor is not available; skipping obsolete DNSBL list step.", flush=True)

ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pfblockerng/pfblockerng_update.php", "pfb_force_update")
setCheckboxState("pfb_force_update", True)
clickBtn(None, None, "run", "ID", checkForStale =True)

ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pfblockerng/pfblockerng_update.php", "pfb_force_reload")
setCheckboxState("pfb_force_reload", True)
setCheckboxState("pfb_reload_option_all", True)
clickBtn(None, None, "run", "ID", checkForStale =True)

ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/diag_command.php", "txtCommand")
fillText(None, None, "txtCommand", "ID", "curl -o /usr/local/bin/chngDNSBL.php http://192.168.1.247/chngDNSBL_(v2.0).txt")
clickBtn(None, None, "//form[1]/div[1]/div[2]/div[1]/div[1]/button[2]", "XPATH", checkForStale =True)
outputElements = driver.find_elements(By.TAG_NAME, "pre")
outputText = ""
if len(outputElements) > 0:
    outputText = outputElements[0].get_attribute("innerHTML")
if "" != outputText:
    exit("Unable to download file 'chngDNSBL.php'.")


add_cron("58", "9-15", "*", "*", "1-6", "root", "/usr/local/bin/php /usr/local/bin/chngDNSBL.php Social_Block eW91dHViZS5jb20= >> /var/log/chngDNSBL.log")
add_cron("58", "0-8,16-23", "*", "*", "*", "root", "/usr/local/bin/php /usr/local/bin/chngDNSBL.php Social_Block >> /var/log/chngDNSBL.log")
