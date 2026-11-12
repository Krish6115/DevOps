from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def getExistingCaptivePortalIPs():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_captiveportal_ip.php?zone="+CaptivePortalZoneName, "showinfo0")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


def applyCaptivePortalIPChangesIfNeeded():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_captiveportal_ip.php?zone="+CaptivePortalZoneName, "showinfo0")
    applyBtns = [
        btn for btn in driver.find_elements(By.CLASS_NAME, "btn-success")
        if btn.get_attribute("value") == "Apply Changes"
    ]
    if len(applyBtns) == 0:
        print("No pending Captive Portal IP changes to apply.", flush=True)
        return
    applyBtns[0].click()
    WebDriverWait(driver, 60).until(
        ec.visibility_of_element_located((By.XPATH, "//div[contains(@class,'alert-success')]"))
    )
    print("Captive Portal IP changes applied.", flush=True)


if(actionTaken=="reset_add"):
    while True:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_captiveportal_ip.php?zone="+CaptivePortalZoneName, "showinfo0")
        IPs_table = driver.find_elements_by_class_name("fa-trash");
        rows_count = len(IPs_table);
        print ('Current existing IP count: %s' % ((repr(rows_count).split(".")[0]).strip()))
        if rows_count > 0:
            if rows_count <= 5:
                print ('Sleeping extra because now current mac are <= 5')
                time.sleep(2)
            clickBtn(None, None, IPs_table[0], "OBJECT", checkForStale =True, isAlert =True)
        else:
            print ('All existing IPs deleted.')
            break


tabulardata = fetchData("captiveportal_ipaddrs")
existingIPs = getExistingCaptivePortalIPs()
for rows in tabulardata:
    sno = rows[0]
    ipaddr = rows[1]
    descr = rows[2]

    if sno != "":
        print ("Sno:"+sno+", IP address:"+ipaddr+", Descr:"+descr)
        if ipaddr.lower() in existingIPs:
            print("Captive Portal IP already exists: "+ipaddr, flush=True)
            continue
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_captiveportal_ip_edit.php?zone="+CaptivePortalZoneName+"&act=add", "ip")
        fillText(None, None, "ip", "ID", ipaddr)
        fillText(None, None, "descr", "ID", descr)
        clickBtn(None, None, "save", "ID", checkForStale =True)
        waitForObjId("showinfo0")
        existingIPs += " " + ipaddr.lower()
applyCaptivePortalIPChangesIfNeeded()
