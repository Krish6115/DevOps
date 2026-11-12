from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_dhcp.php", "deftime")
fillText(None, None, "deftime", "ID", "31536000") # DHCP Server range change
fillText(None, None, "maxtime", "ID", "31536001")
clickBtn(None, None, "save", "ID", checkForStale =True)
WebDriverWait(driver, 30).until(lambda driverObj: len(driverObj.find_elements(By.XPATH, "//*[contains(@class,'alert')]")) > 0 or len(driverObj.find_elements(By.ID, "deftime")) > 0)
applyChangesBtn()
