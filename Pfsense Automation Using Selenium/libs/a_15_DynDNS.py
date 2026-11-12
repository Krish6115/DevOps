from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

# DYNDNS
ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_dyndns_edit.php", "type")
selectByValueById(None, "type", "freedns")
selectByValueById(None, "interface", "wan")
fillText(None, None, "host", "ID", dynamicDNSHost)
verboselog = driver.find_element(By.ID, "verboselog")
if not verboselog.is_selected():
    verboselog.click()
fillText(None, None, "username", "ID", dynamicDNSEmail)
fillText(None, None, "passwordfld", "ID", dynamicDNSKey)
fillText(None, None, "passwordfld_confirm", "ID", dynamicDNSKey)
clickBtn(None, None, "save", "ID", checkForStale =True)
waitForObjXpath("//div[@class='container static']/form")
