import os

from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

# Navigate to the Path
ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_captiveportal_zones_edit.php", "zone")
fillText(None, None, "zone", "ID", CaptivePortalZoneName) # Captive Portal Zone
fillText(None, None, "descr", "ID", CaptivePortalZoneName) # Captive Portal Zone
clickBtn(None, None, "Submit", "ID", checkForStale =True)
if "already exists" in driver.find_element(By.TAG_NAME, "body").text.lower():
    print("Captive Portal zone already exists: "+CaptivePortalZoneName, flush=True)
else:
    WebDriverWait(driver, 60).until(lambda currentDriver: "captive portal" in currentDriver.title.lower())
