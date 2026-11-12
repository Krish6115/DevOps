from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def setCheckboxState(elementId, shouldBeChecked):
    checkbox = driver.find_element(By.ID, elementId)
    if checkbox.is_selected() != shouldBeChecked:
        checkbox.click()


ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_unbound.php", "active_interface[]") # Navigate to the Path Enable DNS Resolver

selectByValueById(None, "active_interface[]", ["lan","lo0"], deSelectElementValObj ="all")
selectByValueById(None, "outgoing_interface[]", ( [WANInterfaceID.lower() for WANInterfaceID in WANInterfaceIDs] + ["lan"] ), deSelectElementValObj ="all")

setCheckboxState("forwarding", True)
setCheckboxState("regdhcp", True)
setCheckboxState("regdhcpstatic", True)
clickBtn(None, None, "save", "ID", checkForStale =True)
waitForSucessDivAndButton()
applyChangesBtn()
#clickBtn(None, None, "//div[@class='container static']/div[@class='alert alert-warning clearfix']/form[1]/button[@class='btn btn-success']", "XPATH", checkForStale =True)
#waitForSucessDiv()
