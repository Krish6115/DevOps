from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

from selenium.common.exceptions import NoSuchElementException

_firewall_rule_text_cache = {}
_nat_rule_text_cache = None

def selectByTextOrValue(selectElementId, value):
    valueLower = value.lower()
    if valueLower == "single host or alias":
        selectByValueById(None, selectElementId, "single")
    elif valueLower == "lan net":
        selectByValueById(None, selectElementId, "lan")
    elif valueLower == "wan net":
        selectByValueById(None, selectElementId, "wan")
    elif valueLower.endswith(" net") and value[:-4] in WANInterfaceNames:
        selectByValueById(None, selectElementId, WANInterfaceIDs[WANInterfaceNames.index(value[:-4])].lower())
    elif valueLower in ["any", "single", "network", "wan", "lan", "wanip", "lanip"]:
        selectByValueById(None, selectElementId, valueLower)
    else:
        selectByValueById(None, selectElementId, value, selectBy ="TEXT")


def selectInterface(selectElementId, interfaceName):
    if interfaceName in WANInterfaceNames:
        selectByValueById(None, selectElementId, WANInterfaceIDs[WANInterfaceNames.index(interfaceName)].lower())
    elif interfaceName == LANInterfaceID:
        selectByValueById(None, selectElementId, LANInterfaceID.lower())
    else:
        selectByValueById(None, selectElementId, interfaceName, selectBy ="TEXT")


def getExistingAliases():
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_aliases.php")
    if loginIfRequired():
        getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_aliases.php")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


def _visible_page_text():
    return driver.find_element(By.TAG_NAME, "body").text.lower()


def _contains_all(text, values):
    for value in values:
        value = str(value).strip().lower()
        if value and value not in text:
            return False
    return True


def firewallRuleExists(interfaceName, protocol, source_type, source_add, dest_type, dest_add, dest_ports, gateway, inpipe, outpipe, descr):
    global _firewall_rule_text_cache
    interfaceId = interfaceName
    if interfaceName in WANInterfaceNames:
        interfaceId = WANInterfaceIDs[WANInterfaceNames.index(interfaceName)]
    elif interfaceName == LANInterfaceID:
        interfaceId = LANInterfaceID
    interfaceKey = str(interfaceId).lower()
    if interfaceKey not in _firewall_rule_text_cache:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_rules.php?if="+interfaceKey, "ruletable")
        _firewall_rule_text_cache[interfaceKey] = _visible_page_text()
    pageText = _firewall_rule_text_cache[interfaceKey]
    if descr and descr.lower() in pageText:
        return True
    signature = [protocol, source_add, dest_add, dest_ports, gateway, inpipe, outpipe]
    if source_type and source_type.lower() not in ["any", "single host or alias"]:
        signature.append(source_type)
    if dest_type and dest_type.lower() not in ["any", "single host or alias"]:
        signature.append(dest_type)
    return _contains_all(pageText, signature)


def natRuleExists(interfaceName, protocol, dest_ports, nat_ip, nat_ports, descr):
    global _nat_rule_text_cache
    if _nat_rule_text_cache is None:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_nat.php", "ruletable")
        _nat_rule_text_cache = _visible_page_text()
    pageText = _nat_rule_text_cache
    if descr and descr.lower() in pageText:
        return True
    return _contains_all(pageText, [interfaceName, protocol, dest_ports, nat_ip, nat_ports])


if(actionTaken=="reset_add"):
    ## 01 Firewall Rules all entries are going to be removed.
    allInterfaces = WANInterfaceIDs.copy()
    allInterfaces.append(LANInterfaceID)
    for interface in allInterfaces:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_rules.php?if="+str(interface.lower()), "ruletable")
        rulesTbl = driver.find_element_by_id("ruletable")
        isRuleSelected = False
        if "fa-trash" in rulesTbl.get_attribute('innerHTML'):
            rulesRows = rulesTbl.find_elements_by_xpath("./tbody[@class='user-entries ui-sortable']/tr")
            for rulesRow in rulesRows:
                try:
                    rulesRow.find_element_by_xpath("./td[1]/input")
                except NoSuchElementException:
                    continue
                rules_td_desrc = rulesRow.find_element_by_xpath("./td[12]")
                if rules_td_desrc.text != "Default allow LAN IPv6 to any rule" and rules_td_desrc.text != "Default allow LAN to any rule":
                    clickBtn(None, None, rulesRow.find_element_by_xpath("./td[1]/input"), "OBJECT")
                    isRuleSelected = True
        if isRuleSelected:
            clickBtn(None, None, rulesRow.find_element_by_xpath("//nav[@class='action-buttons']/button[@class='btn btn-danger btn-sm']"), "OBJECT", checkForStale =True, isAlert =True)
            applyChangesBtn()
        else:
            print (("-"*40)+"\nNo existing Firewall Rules found.\n"+("-"*40))
    ## 02 Firewall NAT all entries are going to be removed.
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_nat.php", "ruletable")
    rulesTbl = driver.find_element_by_id("ruletable")
    rulesRows = rulesTbl.find_elements_by_xpath("./tbody[@class='user-entries ui-sortable']/tr")
    isRuleSelected = False
    for rulesRow in rulesRows:
        if "<td" in rulesRow.get_attribute('innerHTML'):
            tdEle = rulesRow.find_element_by_xpath("./td[1]")
            if "<input" in tdEle.get_attribute('innerHTML'):
                rules_td_desrc = rulesRow.find_element_by_xpath("./td[12]")
                if "DO NOT EDIT" not in rules_td_desrc.text:
                    clickBtn(None, None, rulesRow.find_element_by_xpath("./td[1]/input"), "OBJECT")
                    isRuleSelected = True
    if isRuleSelected:
        clickBtn(None, None, rulesRow.find_element_by_xpath("//nav[@class='action-buttons']/button[@class='btn btn-danger btn-sm']"), "OBJECT", checkForStale =True, isAlert =True)
        applyChangesBtn()
    else:
        print (("-"*40)+"\nNo existing NAT Entries found.\n"+("-"*40))
    ## 03 Firewall Aliases all entries are going to be removed.
    errorCnt = 0
    while True:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_aliases.php", "mainarea")
        aliasesTbl = driver.find_elements_by_xpath("//table[@class='table table-striped table-hover table-condensed sortable-theme-bootstrap']")[0]
        if "fa-trash" in aliasesTbl.get_attribute('innerHTML'):
            trashBtns = aliasesTbl.find_elements_by_class_name("fa-trash")
            rows_count = len(trashBtns);
            print ('Current existing aliases count: %s' % ((repr(rows_count).split(".")[0]).strip()))
            if ( errorCnt >= len(trashBtns) ):
                errorCnt = 0
            if rows_count > 0:
                if rows_count <= 5:
                    print ('Sleeping extra because now current aliases are <= 5')
                    time.sleep(2)
                clickBtn(None, None, trashBtns[errorCnt], "OBJECT", checkForStale =True, isAlert =True)
                containerDiv = driver.find_element_by_xpath("//div[@class='container static']")
                isErrorDiv = containerDiv.find_element_by_xpath("./div[1]")
                if ( isErrorDiv.get_attribute("class") == "alert alert-danger clearfix" ):
                    errorCnt += 1
        else:
            print ('All existing aliases deleted.')
            break
    applyChangesBtn()


#
#
#
#  All deletion part is done.
#  We have deleted as of now, in the sequence
#        a) Firewall rules of all (lan,wan,opt1)
#        b) NAT entries
#        c) Aliases
#  Now we are going to create, in the sequence
#        a) Aliases
#        b) Firewall rules of all (lan,wan,opt1)
#        c) NAT entries
#
#
#
#


tabulardata = fetchData("aliases")
existingAliases = getExistingAliases()
aliasChanges = 0
for rows in tabulardata:
    sno = rows[0]
    name = rows[1]
    aliasType = rows[2]
    descrs = rows[3]
    ipaddresses = rows[4]
    valueDescrs = rows[5]

    if sno != "":
        print ("Sno:"+sno+", Name:"+name+", Alias Type:"+aliasType+", Description:"+descrs+", IP Addresses:"+ipaddresses+", Values Descrs:"+valueDescrs)
        if name.lower() in existingAliases:
            print("Alias already exists: "+name, flush=True)
            continue
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_aliases_edit.php?tab=ip", "name")
        fillText(None, None, "name", "ID", name)
        selectByValueById(None, "type", aliasType, selectBy ="TEXT")
        fillText(None, None, "descr", "ID", descrs)
        address_cnt=0
        if len(ipaddresses) > 0:
            ipaddressesArr = ipaddresses.split(",")
            valueDescrsArr = valueDescrs.split(",")
            for ipaddress in ipaddressesArr:
                if (address_cnt != 0) and (address_cnt % 100 == 0):
                    keepSessionAlive()
                ipaddr = ipaddress
                subnetCIDR = ""
                if aliasType == "Network(s)":
                    subnetCIDR = ( ipaddr.split("/")[1] ).strip()
                    ipaddr = ( ipaddr.split("/")[0] ).strip()
                fillText(None, None, "address"+str(address_cnt), "ID", ipaddr)
                if aliasType == "Network(s)":
                    selectByValueById(None, "address_subnet"+str(address_cnt), subnetCIDR, selectBy ="TEXT")
                if len(valueDescrsArr) - 1 > address_cnt:
                    fillText(None, None, "detail"+str(address_cnt), "ID", valueDescrsArr[address_cnt])
                clickBtn(None, None, "addrow", "ID")
                address_cnt = address_cnt+1
        clickBtn(None, None, "save", "ID")
        waitForSucessDivAndButton()
        existingAliases += " " + name.lower()
        aliasChanges += 1
if aliasChanges > 0:
    applyChangesBtn()
    waitForSucessDiv()
else:
    print("No alias changes to apply.", flush=True)

# Enter firewall rules into system
tabulardata = fetchData("fw_rules")
ruleChanges = 0
for rows in tabulardata:
    sno = rows[0]
    action = rows[1]
    intfs = rows[2]
    protocol = rows[3]
    source_invt = rows[4]
    source_type = rows[5]
    source_add = rows[6]
    source_ports = rows[7]
    dest_invt = rows[8]
    dest_type = rows[9]
    dest_add = rows[10]
    dest_ports = rows[11]
    gateway = rows[12]
    inpipe = rows[13]
    outpipe = rows[14]
    descr = rows[15]

    if sno != "":
        print ("Sno:"+sno+", Action:"+action+", Interfaces:"+intfs+", Protocol:"+protocol
               +', Source Invert:'+source_invt+', Source Type:'+source_type+', Source Address:'+source_add+', Source Ports:'+source_ports
               +', Destination Invert:'+dest_invt+', Destination Type:'+dest_type+', Destination Address:'+dest_add+', Destination Ports:'+dest_ports
               +", Gateway:"+gateway+", InPipe:"+inpipe+", OutPipe:"+outpipe+", Description:"+descr)
        intfsArr = intfs.split(",")
        for intf in intfsArr:
            if firewallRuleExists(intf, protocol, source_type, source_add, dest_type, dest_add, dest_ports, gateway, inpipe, outpipe, descr):
                print("Firewall rule already exists for interface: "+intf, flush=True)
                continue
            # getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_rules_edit.php?if="+intf+"&after=-1")
            ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_rules_edit.php?if=lan&after=-1", "type")
            selectByValueById(None, "type", action, selectBy ="TEXT")
            selectInterface("interface", intf)
            selectByValueById(None, "proto", protocol, selectBy ="TEXT")
            if source_invt == "Yes" or source_invt == "yes":
                clickBtn(None, None, "srcnot", "ID")
            if source_type != "":
                selectByTextOrValue("srctype", source_type)
            if source_add != "":
                fillText(None, None, "src", "ID", source_add)
            if source_ports != "":
                btnSrcToggleDiv = driver.find_element_by_xpath("//form[1]/div[2]/div[2]/div[2]")
                btnSrcToggleDivClass = btnSrcToggleDiv.get_attribute('class')
                if not " hidden" in btnSrcToggleDivClass:
                    clickBtn(None, None, "btnsrctoggle", "ID")
            if source_ports != "":
                fillText(None, None, "srcbeginport_cust", "ID", source_ports)
            if source_ports != "":
                fillText(None, None, "srcendport_cust", "ID", source_ports)
            if dest_invt == "Yes" or dest_invt == "yes":
                clickBtn(None, None, "dstnot", "ID")
            if dest_type != "":
                selectByTextOrValue("dsttype", dest_type)
            if dest_add != "":
                fillText(None, None, "dst", "ID", dest_add)
            if dest_ports != "":
                fillText(None, None, "dstbeginport_cust", "ID", dest_ports)
            if dest_ports != "":
                fillText(None, None, "dstendport_cust", "ID", dest_ports)
            clickBtn(None, None, "btnadvopts", "ID")
            if gateway != "":
                selectByValueById(None, "gateway", gateway)
            if inpipe != "":
                selectByValueById(None, "dnpipe", inpipe)
            if outpipe != "":
                selectByValueById(None, "pdnpipe", outpipe)
            if descr != "":
                fillText(None, None, "descr", "ID", descr)
            clickBtn(None, None, "save", "ID")
            waitForSucessDivAndButton()
            ruleChanges += 1
if ruleChanges > 0:
    applyChangesBtn()
    waitForSucessDiv()
else:
    print("No firewall rule changes to apply.", flush=True)

# Enter NAT details into system
tabulardata = fetchData("NATs")
natChanges = 0
for rows in tabulardata:
    sno = rows[0]
    intfs = rows[1]
    protocol = rows[2]
    source_type = rows[3]
    source_add = rows[4]
    source_ports = rows[5]
    dest_type = rows[6]
    dest_add = rows[7]
    dest_ports = rows[8]
    nat_ip = rows[9]
    nat_ports = rows[10]
    descr = rows[11]

    if sno != "":
        print ("Sno:"+sno+", Interfaces:"+intfs+", Protocol:"+protocol
               +', Source Type:'+source_type+', Source Address:'+source_add+', Source Ports:'+source_ports
               +', Destination Type:'+dest_type+', Destination Address:'+dest_add+', Destination Ports:'+dest_ports
               +", NAT IP:"+nat_ip+", NAT Ports:"+nat_ports+", Description:"+descr)
        intfsArr = intfs.split(",")
        for intf in intfsArr:
            if natRuleExists(intf, protocol, dest_ports, nat_ip, nat_ports, descr):
                print("NAT entry already exists for interface: "+intf+" / "+descr, flush=True)
                continue
            ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_nat_edit.php", "interface")
            selectInterface("interface", intf)
            selectByValueById(None, "proto", protocol, selectBy ="TEXT")
            clickBtn(None, None, "btnsrcadv", "ID")
            if source_type != "":
                selectByTextOrValue("srctype", source_type)
            if source_add != "":
                fillText(None, None, "src", "ID", source_add)
            if source_ports != "":
                selectByValueById(None, "srcbeginport", "Other", selectBy ="TEXT")
                fillText(None, None, "srcbeginport_cust", "ID", source_ports)
            if source_ports != "":
                selectByValueById(None, "srcendport", "Other", selectBy ="TEXT")
                fillText(None, None, "srcendport_cust", "ID", source_ports)
            if dest_type != "":
                selectByTextOrValue("dsttype", dest_type)
            if dest_add != "":
                fillText(None, None, "dst", "ID", dest_add)
            if dest_ports != "":
                selectByValueById(None, "dstbeginport", "Other", selectBy ="TEXT")
                fillText(None, None, "dstbeginport_cust", "ID", dest_ports)
            if dest_ports != "":
                selectByValueById(None, "dstendport", "Other", selectBy ="TEXT")
                fillText(None, None, "dstendport_cust", "ID", dest_ports)
            fillText(None, None, "localip", "ID", nat_ip)
            fillText(None, None, "localbeginport_cust", "ID", nat_ports)
            if descr != "":
                fillText(None, None, "descr", "ID", descr)
            #time.sleep(10)
            clickBtn(None, None, "save", "ID", checkForStale =True)
            waitForSucessDivAndButton()
            natChanges += 1
if natChanges > 0:
    applyChangesBtn()
    waitForSucessDiv()
else:
    print("No NAT changes to apply.", flush=True)
