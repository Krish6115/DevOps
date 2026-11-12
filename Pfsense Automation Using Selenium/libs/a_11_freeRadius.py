import os

from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def setCheckboxState(elementId, shouldBeChecked):
    checkbox = driver.find_element(By.ID, elementId)
    if checkbox.is_selected() != shouldBeChecked:
        checkbox.click()


ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg_edit.php?xml=freeradiussettings.xml&id=0", "varsettingsauthbadpass")
selectByValueById(None, "varsettingsauthbadpass", "yes") # Freeradius Settings Authentication Success
selectByValueById(None, "varsettingsauthgoodpass", "yes") # Freeradius Settings Authentication Failure
selectByValueById(None, "varsettingsstrippednames", "yes") # Freeradius Settings Stripped Name
selectByValueById(None, "varsettingshostnamelookups", "yes") # Freeradius Settings Hostnamelookup
setCheckboxState("varsettingsenablemacauth", True) # Enable Plain Mac Auth
clickBtn(None, None, "submit", "ID", checkForStale =True)
waitForObjId("varsettingsauthbadpass")

# Navigate to the Path
ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg_edit.php?xml=freeradiusinterfaces.xml&id=0", "varinterfaceip")
fillText(None, None, "varinterfaceip", "ID", "*") # General Configuration Ip Address
fillText(None, None, "varinterfaceport", "ID", "1812") # General Configuration Port Address
selectByValueById(None, "varinterfacetype", "auth") # General Configuration Interface Type
selectByValueById(None, "varinterfaceipversion", "ipaddr") # General Configuration Ip Version
clickBtn(None, None, "submit", "ID", checkForStale =True)
waitForObjId("id_0")

# Navigate to the Path
ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg_edit.php?xml=freeradiusinterfaces.xml&id=1", "varinterfaceip")
fillText(None, None, "varinterfaceip", "ID", "*") # General Configuration Ip Address
fillText(None, None, "varinterfaceport", "ID", "1813") # General Configuration Port Address
selectByValueById(None, "varinterfacetype", "acct") # General Configuration Interface Type
selectByValueById(None, "varinterfaceipversion", "ipaddr") # General Configuration Ip Version
clickBtn(None, None, "submit", "ID", checkForStale =True)
waitForObjId("id_1")

# Navigate to the Path
ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/pkg_edit.php?xml=freeradiusclients.xml&id=0", "varclientip") # General Configuration
fillText(None, None, "varclientip", "ID", LANInterfaceIP) # Client Ip Address
fillText(None, None, "varclientshortname", "ID", "captive_portal") # Client Shortname
fillText(None, None, "varclientsharedsecret", "ID", CaptivePortalPassword) # Client Shared Secret
clickBtn(None, None, "submit", "ID", checkForStale =True)
waitForObjId("id_0")
