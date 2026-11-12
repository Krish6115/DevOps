from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *


def getExistingStaticMappings():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_dhcp.php", "range_from")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


def applyDhcpChangesIfNeeded():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_dhcp.php", "range_from")
    applyBtns = [
        btn for btn in driver.find_elements(By.CLASS_NAME, "btn-success")
        if btn.get_attribute("value") == "Apply Changes"
    ]
    if len(applyBtns) == 0:
        print("No pending DHCP changes to apply.", flush=True)
        return
    applyBtns[0].click()
    WebDriverWait(driver, 60).until(
        ec.visibility_of_element_located((By.XPATH, "//div[contains(@class,'alert-success')]"))
    )
    print("DHCP changes applied.", flush=True)


if(actionTaken=="reset_add"):
    while True:
        getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_dhcp.php")
        driver.execute_script("document.getElementsByClassName('sortable-theme-bootstrap')[0].scrollIntoView()")
        staticMappingsTable = driver.find_element_by_xpath("//table[@class='table table-striped table-hover table-condensed sortable-theme-bootstrap']")
        if "fa-trash" in staticMappingsTable.get_attribute('innerHTML'):
            dhcp_table = driver.find_elements_by_class_name("fa-trash");
            dhcp_table.pop(0)
            rows_count = len(dhcp_table);
            print ('Current existing DHCP clients count: %s' % ((repr(rows_count).split(".")[0]).strip()))
            if rows_count > 0:
                if rows_count <= 5:
                    print ('Sleeping extra because now current DHCP clients are <= 5')
                    time.sleep(2)
                clickBtn(None, None, dhcp_table[0], "OBJECT", checkForStale =True, isAlert =True)
            else:
                print ('All existing DHCP clients deleted.')
                break
        else:
            print ('All existing DHCP clients deleted.')
            break


tabulardata = fetchData("DHCPs")
existingMappings = getExistingStaticMappings()
for rows in tabulardata:
    sno = rows[0]
    mac = rows[1]
    cid = rows[2]
    ipaddr = rows[3]
    hostname = rows[4]
    descr = rows[5]

    if sno != "":
        print ("Sno:"+sno+", MAC:"+mac+", CID:"+cid+", IPAddr:"+ipaddr+", Hostname:"+hostname+", Descr:"+descr, flush=True)
        if mac.lower() in existingMappings or ipaddr.lower() in existingMappings:
            print ("DHCP mapping already exists: "+ipaddr+" / "+mac, flush=True)
            continue
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_dhcp_edit.php?if=lan", "mac")
        fillText(None, None, "mac", "ID", mac)
        fillText(None, None, "cid", "ID", cid)
        fillText(None, None, "ipaddr", "ID", ipaddr)
        fillText(None, None, "hostname", "ID", hostname)
        fillText(None, None, "descr", "ID", descr)
        clickBtn(None, None, "save", "ID", checkForStale =True)
        waitForSucessDivAndButton()
        existingMappings += " " + mac.lower() + " " + ipaddr.lower()
applyDhcpChangesIfNeeded()
