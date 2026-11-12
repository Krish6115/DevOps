from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def getGatewayGroupEditUrl(groupName):
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/system_gateway_groups.php", "topmenu")
    for row in driver.find_elements(By.XPATH, "//table[contains(@class,'table')]/tbody/tr"):
        cols = row.find_elements(By.TAG_NAME, "td")
        if len(cols) > 0 and cols[0].text.strip() == groupName:
            editLinks = row.find_elements(By.XPATH, ".//a[contains(@href, 'system_gateway_groups_edit.php?id=')]")
            if len(editLinks) > 0:
                return editLinks[0].get_attribute("href")
            return ""
    return None


def validateGatewayGroupPage():
    missingGateways = []
    for gatewayName in WANGatewayNames:
        if len(driver.find_elements(By.ID, gatewayName)) == 0:
            missingGateways.append(gatewayName)
    if len(missingGateways) > 0:
        raise RuntimeError("Gateway selectors missing on Gateway Group page: "+", ".join(missingGateways))


def configureGatewayGroup(index1, editUrl):
    if editUrl is None:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/system_gateway_groups_edit.php", "name")
        fillText(None, None, "name", "ID", GatewayGroupNames[index1])
    else:
        if editUrl == "":
            raise RuntimeError("Gateway Group exists but edit link was not found: "+GatewayGroupNames[index1])
        ensureOnPage(editUrl, "name")

    validateGatewayGroupPage()
    GatewayGroupSeqsArr = list(GatewayGroupSeqs[index1])
    if len(GatewayGroupSeqsArr) != len(WANGatewayNames):
        raise RuntimeError("GatewayGroupSeq does not match gateway count for "+GatewayGroupNames[index1])

    needsSave = editUrl is None
    for index2 in range(len(WANGatewayNames)):
        currentTier = Select(driver.find_element(By.ID, WANGatewayNames[index2])).first_selected_option.get_attribute("value")
        if currentTier != GatewayGroupSeqsArr[index2]:
            selectByValueById(None, WANGatewayNames[index2], GatewayGroupSeqsArr[index2])
            needsSave = True
    currentTrigger = Select(driver.find_element(By.ID, "trigger")).first_selected_option.get_attribute("value")
    if currentTrigger != "down":
        selectByValueById(None, "trigger", "down")
        needsSave = True

    for gatewaySelect in driver.find_elements(By.XPATH, "//select[contains(@class, 'row') and not(contains(@id, '_vip'))]"):
        gatewaySelectId = gatewaySelect.get_attribute("id")
        if gatewaySelectId not in WANGatewayNames:
            currentTier = Select(gatewaySelect).first_selected_option.get_attribute("value")
            optionValues = [option.get_attribute("value") for option in gatewaySelect.find_elements(By.TAG_NAME, "option")]
            if currentTier != "0" and "0" in optionValues:
                selectByValueById(None, gatewaySelectId, "0")
                needsSave = True

    if not needsSave:
        print("Gateway Group already configured: "+GatewayGroupNames[index1])
        return

    clickBtn(None, None, "save", "ID", checkForStale =True)
    WebDriverWait(driver, 30).until(lambda driverObj: len(driverObj.find_elements(By.ID, "topmenu")) > 0)
    applyChangesBtn()
    print("Gateway Group configured: "+GatewayGroupNames[index1])


for index1 in range(len(GatewayGroupNames)):
    configureGatewayGroup(index1, getGatewayGroupEditUrl(GatewayGroupNames[index1]))

#clickBtn(None, None, "//div[@class='container static']/div[@class='alert alert-warning clearfix']/form[1]/button[@class='btn btn-success']", "XPATH", checkForStale =True)
applyChangesBtn()
