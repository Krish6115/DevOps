from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def getExistingFreeRadiusUsers():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg.php?xml=freeradius.xml", "mainarea")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


def applyFreeRadiusUserChangesIfNeeded():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg.php?xml=freeradius.xml", "mainarea")
    applyBtns = [
        btn for btn in driver.find_elements(By.CLASS_NAME, "btn-success")
        if btn.get_attribute("value") == "Apply Changes"
    ]
    if len(applyBtns) == 0:
        print("No pending FreeRADIUS user changes to apply.", flush=True)
        return
    applyBtns[0].click()
    WebDriverWait(driver, 60).until(
        ec.visibility_of_element_located((By.XPATH, "//div[contains(@class,'alert-success')]"))
    )
    print("FreeRADIUS user changes applied.", flush=True)


ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg.php?xml=freeradius.xml", "mainarea")
usersTable = driver.find_element_by_xpath("//table[@id='mainarea']")

if(actionTaken=="reset_add"):
    while True:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg.php?xml=freeradius.xml", "mainarea")
        usersTable = driver.find_element_by_xpath("//table[@id='mainarea']")
        if "fa-trash" in usersTable.get_attribute('innerHTML'):
            users_table = driver.find_elements_by_class_name("fa-trash");
            rows_count = len(users_table);
            print ('Current existing users count: %s' % ((repr(rows_count).split(".")[0]).strip()))
            if rows_count > 0:
                if rows_count <= 5:
                    print ('Sleeping extra because now current mac are <= 5')
                    time.sleep(2)
                clickBtn(None, None, users_table[0], "OBJECT", checkForStale =True, isAlert =True)
            else:
                print ('All existing users deleted.')
                break
        else:
            print ('All existing users deleted.')
            break


tabulardata = fetchData("freeradius_users")
existingUsers = getExistingFreeRadiusUsers()
for rows in tabulardata:
    sno = rows[0]
    username = rows[1]
    password = rows[2]
    simultconn = rows[3]
    descr = rows[4]
    sessTimeout = rows[5]
    possLoginTimes = rows[6]
    amountOfTime = rows[7]
    trafficAmt = rows[8]
    maxBandwidthUp = rows[9]
    maxBandwidthDown = rows[10]

    if sno != "":
        print ("Sno:"+sno+", Username:"+username+", Password:"+password+", Description:"+descr+
                ", Session Timeout:"+sessTimeout+", Possible Login Times:"+possLoginTimes+
                ", Amount Of Time:"+amountOfTime+", Traffic Amount:"+trafficAmt+
                ", Max Bandwidth Up:"+maxBandwidthUp+", Max Bandwidth Down:"+maxBandwidthDown)
        if username.lower() in existingUsers:
            print ("FreeRADIUS user already exists: "+username, flush=True)
            continue
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg.php?xml=freeradius.xml", "mainarea")
        addBtn = driver.find_elements_by_class_name("btn-success")[0]
        getUrl(addBtn.get_attribute("href"))

        fillText(None, None, "varusersusername", "ID", username)
        fillText(None, None, "varuserspassword", "ID", password)
        fillText(None, None, "description", "ID", descr)
        fillText(None, None, "varuserssessiontimeout", "ID", sessTimeout)
        fillText(None, None, "varuserslogintime", "ID", possLoginTimes)
        fillText(None, None, "varusersamountoftime", "ID", amountOfTime)
        fillText(None, None, "varusersmaxtotaloctets", "ID", trafficAmt)
        fillText(None, None, "varusersmaxbandwidthdown", "ID", maxBandwidthDown)
        fillText(None, None, "varusersmaxbandwidthup", "ID", maxBandwidthUp)

        clickBtn(None, None, "submit", "ID", checkForStale =True)
        waitForObjId("pkg_filter")
        existingUsers += " " + username.lower()
applyFreeRadiusUserChangesIfNeeded()
