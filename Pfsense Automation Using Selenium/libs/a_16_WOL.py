from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def getExistingWOLs():
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_wol.php")
    if loginIfRequired():
        getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_wol.php")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


tabulardata = fetchData("WOLs")
existingWOLs = getExistingWOLs()
for rows in tabulardata:
    sno = rows[0]
    intf = rows[1]
    mac = rows[2]
    descr = rows[3]

    if sno != "":
        print ("Sno:"+sno+", Interface:"+intf+", MAC:"+mac+", Descr:"+descr)
        if mac.lower() in existingWOLs:
            print("WOL entry already exists: "+mac, flush=True)
            continue
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_wol_edit.php", "interface")
        selectByValueById(None, "interface", intf, selectBy ="TEXT")
        fillText(None, None, "mac", "ID", mac)
        fillText(None, None, "descr", "ID", descr)
        clickBtn(None, None, "save", "ID", checkForStale =True)
        waitForObjId("if")
        existingWOLs += " " + mac.lower()
applyChangesBtn()
