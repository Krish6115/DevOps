from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

def getExistingDnsOverrides():
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_unbound.php", "active_interface[]")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


if(actionTaken=="reset_add"):
    while True:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_unbound.php", "active_interface[]")
        hostOverridesTbl = driver.find_elements_by_xpath("//table[@class='table table-striped table-hover table-condensed sortable-theme-bootstrap table-rowdblclickedit']")[0]
        if "fa-trash" in hostOverridesTbl.get_attribute('innerHTML'):
            dnsoverrides_table = hostOverridesTbl.find_elements_by_class_name("fa-trash");
            rows_count = len(dnsoverrides_table);
            print ('Current existing mac count: %s' % ((repr(rows_count).split(".")[0]).strip()))
            if rows_count > 0:
                if rows_count <= 5:
                    print ('Sleeping extra because now current mac are <= 5')
                    time.sleep(2)
                clickBtn(None, None, dnsoverrides_table[0], "OBJECT", checkForStale =True, isAlert =True)
            else:
                print ('All existing mac deleted.')
                break
        else:
            print ('All existing mac deleted.')
            break

tabulardata = fetchData("dns_overrides")
existingOverrides = getExistingDnsOverrides()
for rows in tabulardata:
    sno = rows[0]

    if sno != "":
        host = rows[1].split(".", 1)[0]
        domain = rows[1].split(".", 1)[1]
        ipaddress = rows[2]
        print ("Sno:"+sno+", Host:"+host+", Domain:"+domain+", IP Address:"+ipaddress)
        if host.lower() in existingOverrides and domain.lower() in existingOverrides and ipaddress.lower() in existingOverrides:
            print ("DNS override already exists: "+host+"."+domain+" / "+ipaddress, flush=True)
            continue
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/services_unbound_host_edit.php", "host") # Navigate to the Path Enable DNS Resolver
        fillText(None, None, "host", "ID", host)
        fillText(None, None, "domain", "ID", domain)
        fillText(None, None, "ip", "ID", ipaddress)
        clickBtn(None, None, "save", "ID", checkForStale =True)
        waitForSucessDivAndButton()
        existingOverrides += " " + host.lower() + " " + domain.lower() + " " + ipaddress.lower()
applyChangesBtn()
