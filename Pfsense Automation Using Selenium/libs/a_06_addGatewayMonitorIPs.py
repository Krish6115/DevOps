from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def getGatewayEditUrl(gatewayName):
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/system_gateways.php", "gateways")
    for row in driver.find_elements(By.XPATH, "//table[@id='gateways']/tbody/tr"):
        cols = row.find_elements(By.TAG_NAME, "td")
        if len(cols) > 2 and cols[2].text.strip() == gatewayName:
            editLinks = row.find_elements(By.XPATH, ".//a[contains(@href, 'system_gateways_edit.php?id=')]")
            if len(editLinks) > 0:
                return editLinks[0].get_attribute("href")
    return None


if len(WANGatewayNames) != len(WANGatewayMonitorIPs):
    raise RuntimeError("Gateway monitor config length does not match gateway count. Check config.ini.")

for index in range(len(WANGatewayNames)):
    editUrl = getGatewayEditUrl(WANGatewayNames[index])
    if editUrl is None:
        raise RuntimeError("Gateway not found for monitor IP update: "+WANGatewayNames[index])

    ensureOnPage(editUrl, "monitor")
    currentMonitor = driver.find_element(By.ID, "monitor").get_attribute("value")
    if currentMonitor == WANGatewayMonitorIPs[index]:
        print("Gateway monitor already configured: "+WANGatewayNames[index]+" -> "+WANGatewayMonitorIPs[index])
        continue

    fillText(None, None, "monitor", "ID", WANGatewayMonitorIPs[index]) # Gateway Group Entry
    clickBtn(None, None, "save", "ID", checkForStale =True)
    WebDriverWait(driver, 30).until(lambda driverObj: len(driverObj.find_elements(By.ID, "topmenu")) > 0)
    alerts = [alert.text.strip() for alert in driver.find_elements(By.XPATH, "//*[contains(@class,'alert')]") if alert.text.strip()]
    if len(alerts) > 0:
        print("Gateway monitor save alerts for "+WANGatewayNames[index]+": "+" | ".join(alerts))
    applyChangesBtn()
    #clickBtn(None, None, "//div[@class='container static']/div[@class='alert alert-warning clearfix']/form[1]/button[@class='btn btn-success']", "XPATH", checkForStale =True)
    #waitForSucessDiv()
