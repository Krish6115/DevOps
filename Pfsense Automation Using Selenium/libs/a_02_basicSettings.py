from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *
import socket

def setCheckboxState(elementId, shouldBeChecked):
    checkbox = driver.find_element(By.ID, elementId)
    if checkbox.is_selected() != shouldBeChecked:
        checkbox.click()


def isPortOpen(host, port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    try:
        return sock.connect_ex((host, int(port))) == 0
    finally:
        sock.close()


def getActiveWebGuiBaseUrl():
    return "http://"+LANInterfaceIP+":"+LANInterfacePort


def getGatewayNames():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/system_gateways.php", "gateways")
    gatewayNames = []
    for row in driver.find_elements(By.XPATH, "//table[@id='gateways']/tbody/tr"):
        cols = row.find_elements(By.TAG_NAME, "td")
        if len(cols) > 2:
            gatewayNames.append(cols[2].text.strip())
    return gatewayNames


def ensureInterfaceAssigned(interfaceId):
    if interfaceId.lower() in ["wan", "lan"]:
        return
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/interfaces_assign.php")
    if loginIfRequired():
        getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/interfaces_assign.php")
    if driver.find_elements(By.ID, interfaceId.lower()):
        return
    if not driver.find_elements(By.ID, "if_add"):
        raise RuntimeError("Interface "+interfaceId+" is not assigned and no addable network ports are available")
    availablePorts = Select(driver.find_element(By.ID, "if_add")).options
    if len(availablePorts) == 0:
        raise RuntimeError("No available network ports found to assign "+interfaceId)
    print("Assigning "+interfaceId+" to "+availablePorts[0].text)
    availablePorts[0].click()
    clickBtn(None, None, "//button[normalize-space(.)='Add' or @name='add']", "XPATH", checkForStale=True)
    if driver.find_elements(By.ID, "save"):
        clickBtn(None, None, "save", "ID", checkForStale=True)
    waitForObjId(interfaceId.lower())


def ensureWanInterfaceAndGateway(index):
    interfaceId = WANInterfaceIDs[index].lower()
    interfaceName = WANInterfaceNames[index]
    interfaceIp = WANInterfaceIPs[index].lower()
    subnetBits = WANInterfaceSubnetBitCounts[index].lower()
    gatewayName = WANGatewayNames[index]
    gatewayIp = WANGatewayIPs[index].lower()

    ensureInterfaceAssigned(WANInterfaceIDs[index])
    existingGateways = getGatewayNames()
    gatewayExists = gatewayName in existingGateways

    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/interfaces.php?if="+interfaceId, "descr")
    setCheckboxState("enable", True)
    fillText(None, None, "descr", "ID", interfaceName)

    if interfaceIp == "dhcp":
        selectByValueById(None, "type", "dhcp")
        selectByValueById(None, "type6", "none")
    else:
        selectByValueById(None, "type", "staticv4")
        selectByValueById(None, "type6", "none")
        fillText(None, None, "ipaddr", "ID", WANInterfaceIPs[index])
        selectByValueById(None, "subnet", WANInterfaceSubnetBitCounts[index])

        if not gatewayExists:
            clickBtn(None, None, "addgw4", "ID")
            fillText(None, None, "gatewayname4", "ID", gatewayName)
            fillText(None, None, "gatewayip4", "ID", WANGatewayIPs[index])
            fillText(None, None, "gatewaydescr4", "ID", gatewayName)
            clickBtn(None, None, "add4", "ID")
            while "display: none" not in driver.find_element(By.ID, "newgateway4").get_attribute("style"):
                time.sleep(1)
        else:
            selectByValueById(None, "gateway", gatewayName)

    if driver.find_element(By.ID, "blockpriv").is_selected():
        clickBtn(None, None, "blockpriv", "ID")
    if driver.find_element(By.ID, "blockbogons").is_selected():
        clickBtn(None, None, "blockbogons", "ID")

    clickBtn(None, None, "save", "ID", checkForStale=True)
    applyChangesBtn()


initialBaseURL = getActiveWebGuiBaseUrl()
driver.get(initialBaseURL+"/") # Temporary
loginIfRequired(True) # Temporary

processorTextEle = driver.find_element(By.XPATH, "//div[@id='widget-system_information-0_panel-body']/div[@class='table-responsive']/table[@class='table table-hover table-striped table-condensed']/tbody[1]/tr[6]/td[1]")
processorText = processorTextEle.get_attribute("innerHTML")
 
getUrl(initialBaseURL+"/services_dhcp.php")
fillText(None, None, "range_from", "ID", DHCPStartingRange) # DHCP Server range change
fillText(None, None, "range_to", "ID", DHCPEndingRange)
clickBtn(None, None, "save", "ID", checkForStale =True)
applyChangesBtn()
 
getUrl(initialBaseURL+"/system_update_settings.php")
setCheckboxState("disablecheck", True) # Check on Disable Automatic Update
clickBtn(None, None, "save", "ID", checkForStale =True)
waitForSucessDiv()
 
getUrl(initialBaseURL+"/system_advanced_admin.php")
 
# Click the HTTP radio button (the "circle option")
clickBtn(None, None, "//input[@name='webguiproto' and @value='http']", "XPATH")
 
# Fill in the rest of the Admin Access settings
fillText(None, None, "webguiport", "ID", LANInterfacePort)
fillText(None, None, "max_procs", "ID", "5")
setCheckboxState("nodnsrebindcheck", True)
setCheckboxState("nohttpreferercheck", True)
setCheckboxState("pagenamefirst", True)
setCheckboxState("enablesshd", True)
clickBtn(None, None, "save", "ID", checkForStale=True)
 
# Let the Nginx server restart completely (Bypasses the auto-redirect bug)
time.sleep(30)
 
# Build the exact target URL with your new HTTP port variable
newBaseURL = "http://" + LANInterfaceIP + ":" + LANInterfacePort
driver.delete_all_cookies()
 
# Navigate to root and wait for the login field to appear
getUrl(newBaseURL + "/")
waitForObjId("usernamefld")
time.sleep(2)
 
# Log in (False ensures it doesn't wait for dashboard widgets)
loginToWebGUI(adminUsername, adminPassword, False)
 
# Wait for pfSense to process the login POST request
time.sleep(15)
 
# Now explicitly go to the Firewall page
getUrl(newBaseURL + "/system_advanced_firewall.php")
waitForObjId("maximumtableentries")
 
# Execute Firewall settings
fillText(None, None, "maximumtableentries", "ID", "20000000") # Firewall Table Entries
clickBtn(None, None, "save", "ID", checkForStale=True)
waitForSucessDiv()
 
getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/system_advanced_network.php")
setCheckboxState("ipv6allow", False) # Uncheck IPv6 Options
if "Common KVM processor" in processorText:
    setCheckboxState("disablechecksumoffloading", True)
clickBtn(None, None, "save", "ID", checkForStale =True)
waitForSucessDiv()
 
getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/system_advanced_misc.php")
selectByValueById(None, "thermal_hardware", "coretemp") # Cryptographic & Thermal Hardware
selectByValueById(None, "gw_down_kill_states", "none")
setCheckboxState("skip_rules_gw_down", False)
 
# this section  can be disabled anytime if we do not want to use RamDISK for /tmp and /var: Start
# clickBtn(None, None, "use_mfs_tmpvar", "ID")
# fillText(None, None, "use_mfs_tmp_size", "ID", "250")
# fillText(None, None, "use_mfs_var_size", "ID", "1536")
# fillText(None, None, "rrdbackup", "ID", "24")
# fillText(None, None, "dhcpbackup", "ID", "8")
# this section  can be disabled anytime if we do not want to use RamDISK for /tmp and /var: End
 
selectByValueById(None, "harddiskstandby", "60", selectBy ="TEXT") # Hardware Settings
clickBtn(None, None, "save", "ID", checkForStale =True)
waitForSucessDiv()
#waitForObjId("usernamefld")
#time.sleep(300)
#getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort)
#waitForObjId("usernamefld")
#loginToWebGUI(adminUsername, adminPassword, True) # Navigate to the application home page
 
getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/status_logs_settings.php")
clickBtn(None, None, "reverse", "ID")
fillText(None, None, "logfilesize", "ID", "52428800")
clickBtn(None, None, "save", "ID", checkForStale =True)
waitForSucessDiv()
 
# Preserve WAN and gateway routing from Module 1. Deleting or recreating
# gateways here can drop the default route in pfSense 2.8.1.
if not (len(WANInterfaceIDs) == len(WANInterfaceNames) == len(WANInterfaceIPs) == len(WANInterfaceSubnetBitCounts) == len(WANGatewayNames) == len(WANGatewayIPs)):
    raise RuntimeError("WAN interface/gateway config lengths do not match. Check config.ini.")

for index in range(len(WANInterfaceIDs)):
    ensureWanInterfaceAndGateway(index)
print("Gateway configuration verified. Module 2 creates only missing gateways and does not delete existing gateways.")
 
# Navigate to the Path
getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/system.php")
 
# Fill the first DNS server using a 1-indexed XPATH
fillText(None, None, "dns0", "ID", DNSServers[0])
 
# Count existing rows and add more if needed
dnsServersDiv = driver.find_elements(By.XPATH, "//div[@id='container']/form[1]/div[2]/div[@class='panel-body']/div[@class='form-group repeatable']")
if len(DNSServers) > len(dnsServersDiv):
    rowsToBeAdded = len(DNSServers) - len(dnsServersDiv)
    for index in range(0, rowsToBeAdded):
        clickBtn(None, None, "addrow", "ID")
        time.sleep(1)
 
        array_index = len(dnsServersDiv) + index
        fillText(None, None, "dns"+str(array_index), "ID", DNSServers[array_index])
 
# Leave DNS servers on the system default route. Binding DNS to a stale
# gateway name can break resolution after pfSense 2.8.1 gateway changes.
dnsServersDiv = driver.find_elements(By.XPATH, "//div[@id='container']/form[1]/div[2]/div[@class='panel-body']/div[@class='form-group repeatable']")
for index in range(len(dnsServersDiv)):
    try:
        driver.find_element(By.ID, "dnsgw"+str(index))
        selectByValueById(None, "dnsgw"+str(index), "none")
    except Exception:
        print(f"Gateway dropdown 'dnsgw{index}' not present. Skipping explicit assignment.")
 
# Finalize and Save
clickBtn(None, None, "loginshowhost", "ID")
clickBtn(None, None, "save", "ID", checkForStale=True)
WebDriverWait(driver, 30).until(lambda driverObj: len(driverObj.find_elements(By.XPATH, "//div[contains(@class,'alert-success')]")) > 0 or len(driverObj.find_elements(By.ID, "dns0")) > 0)
