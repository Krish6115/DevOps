from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def getExistingCaptivePortalMacs():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_captiveportal_mac.php?zone="+CaptivePortalZoneName, "topmenu")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


def normalizeMac(mac):
    return mac.lower().replace("-", "").replace(":", "").replace(" ", "")


def applyCaptivePortalMacChangesIfNeeded():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_captiveportal_mac.php?zone="+CaptivePortalZoneName, "topmenu")
    applyBtns = [
        btn for btn in driver.find_elements(By.CLASS_NAME, "btn-success")
        if btn.get_attribute("value") == "Apply Changes"
    ]
    if len(applyBtns) == 0:
        print("No pending Captive Portal MAC changes to apply.", flush=True)
        return
    applyBtns[0].click()
    WebDriverWait(driver, 60).until(
        ec.visibility_of_element_located((By.XPATH, "//div[contains(@class,'alert-success')]"))
    )
    print("Captive Portal MAC changes applied.", flush=True)


if(actionTaken=="reset_add"):
    while True:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_captiveportal_mac.php?zone="+CaptivePortalZoneName, "topmenu")
        #driver.execute_script("document.getElementsByClassName('sortable-theme-bootstrap')[0].scrollIntoView()")
        mac_table = driver.find_elements_by_class_name("fa-trash");
        #dhcp_table.pop(0)
        rows_count = len(mac_table);
        print ('Current existing mac count: %s' % ((repr(rows_count).split(".")[0]).strip()))
        if rows_count > 0:
            if rows_count <= 5:
                print ('Sleeping extra because now current mac are <= 5')
                time.sleep(2)
            clickBtn(None, None, mac_table[0], "OBJECT", checkForStale =True, isAlert =True)
        else:
            print ('All existing mac deleted.')
            break


tabulardata = fetchData("captiveportal_MACs")
existingMacs = getExistingCaptivePortalMacs()
for rows in tabulardata:
    sno = rows[0]
    mac = rows[1]
    descr = rows[2]

    if sno != "":
        print ("Sno:"+sno+", MAC:"+mac+", Descr:"+descr)
        if mac.lower() in existingMacs or normalizeMac(mac) in normalizeMac(existingMacs):
            print("Captive Portal MAC already exists: "+mac, flush=True)
            continue
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_captiveportal_mac_edit.php?zone="+CaptivePortalZoneName+"&act=add", "mac")
        fillText(None, None, "mac", "ID", mac)
        fillText(None, None, "descr", "ID", descr)
        clickBtn(None, None, "save", "ID", checkForStale =True)
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_captiveportal_mac.php?zone="+CaptivePortalZoneName, "topmenu")
        existingMacs += " " + mac.lower()
applyCaptivePortalMacChangesIfNeeded()
