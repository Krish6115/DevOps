from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains

# loginToWebGUI(adminUsername, adminPassword, True) # Navigate to the application home page

baseUrl = "http://"+LANInterfaceIP+":"+LANInterfacePort

def waitForTableHeader(headerText):
    wait.until(ec.visibility_of_element_located((By.XPATH, "//table//th[contains(normalize-space(.), '"+headerText+"')]")))


def waitAfterPrivilegeSave():
    privilegeSaveWait = WebDriverWait(driver, 30)
    privilegeSaveWait.until(
        lambda driverObj: (
            len(driverObj.find_elements(By.XPATH, "//table//th[contains(normalize-space(.), 'Group name')]")) > 0 or
            len(driverObj.find_elements(By.ID, "sysprivs[]")) > 0
        )
    )
    if driver.find_elements(By.ID, "sysprivs[]"):
        alerts = driver.find_elements(By.XPATH, "//*[contains(@class,'alert')]")
        for alert in alerts:
            if "Selected privileges is required" in alert.text:
                print ("User Manager: No new privileges selected for group; continuing.")
                return


def ensureGroupManagerList():
    ensureOnPage(baseUrl+"/system_groupmanager.php", "topmenu")
    waitForTableHeader("Group name")


def ensureUserManagerList():
    ensureOnPage(baseUrl+"/system_usermanager.php", "topmenu")
    waitForTableHeader("Username")


def getGroupId(groupname):
    ensureGroupManagerList()
    groupRows = driver.find_elements(By.XPATH, "//table[contains(@class,'table')]/tbody/tr")
    for groupRow in groupRows:
        groupCols = groupRow.find_elements(By.TAG_NAME, "td")
        if len(groupCols) > 0 and groupCols[0].text.strip() == groupname:
            editLinks = groupRow.find_elements(By.XPATH, ".//a[contains(@href, 'groupid=')]")
            if len(editLinks) > 0:
                return re.search(r'groupid=(\d+)', editLinks[0].get_attribute("href")).group(1)
    return None


def getUserExists(username):
    ensureUserManagerList()
    userRows = driver.find_elements(By.XPATH, "//table[contains(@class,'table')]/tbody/tr")
    for userRow in userRows:
        userCols = userRow.find_elements(By.TAG_NAME, "td")
        if len(userCols) > 1 and userCols[1].text.strip() == username:
            return True
    return False


def selectAllOptions(selectElementId):
    driver.execute_script(
        "var selectObj = document.getElementById(arguments[0]);"
        "for (var idx = 0; idx < selectObj.options.length; idx++) {"
        "    selectObj.options[idx].selected = true;"
        "}",
        selectElementId
    )


def deselectOptionByText(selectElementId, optionText):
    return driver.execute_script(
        "var selectObj = document.getElementById(arguments[0]);"
        "for (var idx = 0; idx < selectObj.options.length; idx++) {"
        "    if (selectObj.options[idx].text == arguments[1]) {"
        "        selectObj.options[idx].selected = false;"
        "        return true;"
        "    }"
        "}"
        "return false;",
        selectElementId,
        optionText
    )


def selectGroupForUser(groupname):
    groupSelect = Select(driver.find_element(By.ID, "sysgroups[]"))
    for groupOption in groupSelect.options:
        if groupOption.get_attribute("value") == groupname or groupOption.text.strip() == groupname:
            groupOption.click()
            return True
    print ("User Manager: Group not found:"+groupname)
    return False


# Do user manager over here Start
tabulardata = fetchData("usergroups_previliges")
currentGroupId = None
currentGroupName = None
totalPrivileges = len([rows for rows in tabulardata if rows[0] != "" and rows[2] != ""])
privilegeIndex = 0
for rows in tabulardata:
    sno = rows[0]
    groupname = rows[1]
    prev_single = rows[2]

    if sno != "" and groupname != "":
        currentGroupName = groupname
        print ("Sno:"+sno+", Group Name:"+groupname+", Previlige:"+prev_single)
        if currentGroupId is not None:
            clickBtn(None, None, "save", "ID", checkForStale =True)

        currentGroupId = getGroupId(groupname)
        if currentGroupId is None:
            ensureOnPage(baseUrl+"/system_groupmanager.php?act=new", "groupname")
            fillText(None, None, "groupname", "ID", groupname)
            clickBtn(None, None, "save", "ID", checkForStale =True)
            waitForTableHeader("Group name")
            currentGroupId = getGroupId(groupname)

        ensureOnPage(baseUrl+"/system_groupmanager_addprivs.php?groupid="+str(currentGroupId), "sysprivs[]")
        assprivis = Select(driver.find_element(By.ID, "sysprivs[]"))
        availablePrivilegeTexts = set([asspriv.text for asspriv in assprivis.options])
        selectAllOptions("sysprivs[]")
        #for asspriv in assprivis.options:
        #    assprivis.select_by_visible_text(asspriv.text)

    if sno != "" and prev_single != "":
        privilegeIndex += 1
        print ("User Manager: Processing privilege "+str(privilegeIndex)+"/"+str(totalPrivileges)+" for group "+str(currentGroupName)+": "+prev_single)
        print(prev_single)
        if prev_single in availablePrivilegeTexts:
            deselectOptionByText("sysprivs[]", prev_single)
        else:
            print ('User Manager: Option not found:'+prev_single)
            # exit()

if currentGroupId is not None:
    clickBtn(None, None, "save", "ID", checkForStale =True)
    waitAfterPrivilegeSave()
# ---------------------------------------------------------------------------------

tabulardata = fetchData("users")
for rows in tabulardata:
    sno = rows[0]
    username = rows[1]
    password = rows[2]
    groups = rows[3]
    fullname = rows[4]

    if sno != "":
        print ("Sno:"+sno+", Username:"+username+", Password:"+password+", Groups:"+groups+", Fullname:"+fullname)
        if getUserExists(username):
            print ("User Manager: User already exists:"+username)
            continue

        ensureOnPage(baseUrl+"/system_usermanager.php?act=new", "usernamefld")
        fillText(None, None, "usernamefld", "ID", username)
        fillText(None, None, "passwordfld1", "ID", password)
        fillText(None, None, "passwordfld2", "ID", password)
        fillText(None, None, "descr", "ID", fullname)

        groupsArr = re.split(r'[,\s]\s*', groups)
        for groupEle in groupsArr:
            if selectGroupForUser(groupEle):
                clickBtn(None, None, "movetoenabled", "ID")
        clickBtn(None, None, "save", "ID", checkForStale =True)
        waitForTableHeader("Username")
applyChangesBtn()



# reboot(LANInterfacePort)

# Change current user password after logged in
# getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/system_usermanager.php?act=edit&userid=1")
# fillText(None, None, "passwordfld1", "ID", "9829012834")
# fillText(None, None, "passwordfld2", "ID", "9829012834")
# clickBtn(None, None, "save", "ID", checkForStale =True)
# waitForObjId("showinfo0")
