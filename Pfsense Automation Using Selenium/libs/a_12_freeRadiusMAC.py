from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def getExistingFreeRadiusMacs():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg.php?xml=freeradiusauthorizedmacs.xml", "mainarea")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


def applyFreeRadiusMacChangesIfNeeded():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg.php?xml=freeradiusauthorizedmacs.xml", "mainarea")
    applyBtns = [
        btn for btn in driver.find_elements(By.CLASS_NAME, "btn-success")
        if btn.get_attribute("value") == "Apply Changes"
    ]
    if len(applyBtns) == 0:
        print("No pending FreeRADIUS MAC changes to apply.", flush=True)
        return
    applyBtns[0].click()
    WebDriverWait(driver, 60).until(
        ec.visibility_of_element_located((By.XPATH, "//div[contains(@class,'alert-success')]"))
    )
    print("FreeRADIUS MAC changes applied.", flush=True)


if(actionTaken=="reset_add"):
    while True:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg.php?xml=freeradiusauthorizedmacs.xml", "mainarea")
        macTable = driver.find_element_by_xpath("//table[@id='mainarea']")
        if "fa-trash" in macTable.get_attribute('innerHTML'):
            mac_table = driver.find_elements_by_class_name("fa-trash");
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
        else:
            print ('All existing mac deleted.')
            break


tabulardata = fetchData("freeradius_MACs")
existingMacs = getExistingFreeRadiusMacs()
for rows in tabulardata:
    sno = rows[0]
    mac = rows[1]
    descr = rows[2]
    sessTimeout = rows[3]
    possLoginTimes = rows[4]
    amountOfTime = rows[5]
    trafficAmt = rows[6]
    maxBandwidthUp = rows[7]
    maxBandwidthDown = rows[8]

    if sno != "":
        print ("Sno:"+sno+", MAC:"+mac+", Descr:"+descr+", Session Timeout:"+sessTimeout+
                ", Possible Login Times:"+possLoginTimes+", Amount Of Time:"+amountOfTime+
                ", Traffic Amount:"+trafficAmt+", Max Bandwidth Up:"+maxBandwidthUp+
                ", Max Bandwidth Down:"+maxBandwidthDown)
        if mac.lower() in existingMacs:
            print ("FreeRADIUS MAC already exists: "+mac, flush=True)
            continue
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg.php?xml=freeradiusauthorizedmacs.xml", "mainarea")
        addBtn = driver.find_elements_by_class_name("btn-success")[0]
        getUrl(addBtn.get_attribute("href"))

        fillText(None, None, "varmacsaddress", "ID", mac)
        fillText(None, None, "description", "ID", descr)
        fillText(None, None, "varmacssessiontimeout", "ID", sessTimeout)
        fillText(None, None, "varmacslogintime", "ID", possLoginTimes)
        fillText(None, None, "varmacsamountoftime", "ID", amountOfTime)
        fillText(None, None, "varmacsmaxtotaloctets", "ID", trafficAmt)
        fillText(None, None, "varmacsmaxbandwidthdown", "ID", maxBandwidthDown)
        fillText(None, None, "varmacsmaxbandwidthup", "ID", maxBandwidthUp)

        clickBtn(None, None, "submit", "ID", checkForStale =True)
        waitForObjXpath("//a[@href='/pkg.php?xml=freeradiusauthorizedmacs.xml']")
        existingMacs += " " + mac.lower()
applyFreeRadiusMacChangesIfNeeded()
