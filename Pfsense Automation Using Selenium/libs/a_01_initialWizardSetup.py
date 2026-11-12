from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *
 
baseUrl = "http://"+LANInterfaceIP+":"+LANInterfacePort
driver.get(baseUrl+"/")
loginIfRequired()
if driver.find_elements(By.ID, "widgets-col1"):
     print("Setup wizard already completed; skipping Module 1 wizard run.", flush=True)
else:
     driver.get(baseUrl+"/wizard.php?xml=setup_wizard.xml")
 
     clickBtn("next", "ID", "next", "ID", checkForStale =True)
     clickBtn("next", "ID", "next", "ID", checkForStale =True)
     fillText("hostname", "ID","hostname", "ID", "pfsense", isAlert =True)
     fillText(None, None, "domain", "ID", "localdomain", isAlert =True)
     fillText(None, None, "primarydnsserver", "ID", DNSServers[0])
     fillText(None, None, "secondarydnsserver", "ID", DNSServers[1])
     clickBtn(None, None, "next", "ID", checkForStale =True)
     selectByValueById("timeserverhostname", "timezone", "Asia/Kolkata") # Time Server Information
     clickBtn(None, None, "next", "ID", checkForStale =True)
     selectByValueById("configurationtype", "configurationtype", "Static") # Static Ip Configuration
     if driver.find_element(By.ID, "ipaddress").get_attribute("value") != WANInterfaceIPs[0]:
          driver.execute_script("document.getElementById('ipaddress').value = arguments[0];", WANInterfaceIPs[0])
     selectByValueById(None, "subnetmask", WANInterfaceSubnetBitCounts[0])
     fillText(None, None, "upstreamgateway", "ID", WANGatewayIPs[0])
     clickBtn(None, None, "blockrfc1918privatenetworks", "ID")
     clickBtn(None, None, "blockbogonnetworks", "ID")
     clickBtn(None, None, "next", "ID", checkForStale =True)
     clickBtn("lanipaddress", "ID", "next", "ID", checkForStale =True) # ConfigureLanInterface
     fillText("newadminpassword", "ID", "newadminpassword", "ID", adminPassword) # SetAdminWebGUIPassword
     fillText("confirmadminpassword", "ID", "confirmadminpassword", "ID", adminPassword)
     clickBtn(None, None, "next", "ID", checkForStale =True)
     clickBtn("reload", "ID", "reload", "ID", checkForStale =True)
     clickBtn("//input[@value='Finish']", "XPATH", "//input[@value='Finish']", "XPATH", checkForStale =True)
     clickBtn("//div[@id='usage']/div[1]/div[1]/div[2]/button[1]", "XPATH", "//div[@id='usage']/div[1]/div[1]/div[2]/button[1]", "XPATH")
     while ( "display: none" not in driver.find_element(By.ID, "usage").get_attribute("style") ):
          time.sleep(1)
     time.sleep(5)
 
     wait.until(ec.visibility_of_element_located((By.ID, "widgets-col1")))
     reboot(LANInterfacePort)
