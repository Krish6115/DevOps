from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

from selenium.common.exceptions import NoSuchElementException

def getExistingLimiters():
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_shaper_vinterface.php?pipe=")
    if loginIfRequired():
        getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_shaper_vinterface.php?pipe=")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


def getExistingFloatingRules():
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_rules.php?if=FloatingRules")
    if loginIfRequired():
        getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_rules.php?if=FloatingRules")
    return driver.find_element(By.TAG_NAME, "body").text.lower()


existingLimiters = getExistingLimiters()
limiterChanges = 0
for index in range(len(WANInterfaceIDs)):
    uploadLimiter = "Upload_"+WANInterfaceNames[index]
    uploadQueue = uploadLimiter+"_Queue"
    downloadLimiter = "Download_"+WANInterfaceNames[index]
    downloadQueue = downloadLimiter+"_Queue"
    if uploadLimiter.lower() in existingLimiters:
        print("Limiter already exists: "+uploadLimiter, flush=True)
    else:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_shaper_vinterface.php?pipe=new&action=add", "enabled")
        clickBtn(None, None, "enabled", "ID")
        fillText(None, None, "newname", "ID", uploadLimiter)
        BWType = WANUploadSpeeds[index][-4:]
        Speed = WANUploadSpeeds[index][:-4]
        fillText(None, None, "bandwidth0", "ID", Speed)
        if BWType == "MBPS":
            BWTypeSel = "Mb"
        if BWType == "KBPS":
            BWTypeSel = "Kb"
        selectByValueById(None, "bwtype0", BWTypeSel)
        clickBtn(None, None, "save", "ID", checkForStale =True)
        existingLimiters += " " + uploadLimiter.lower()
        limiterChanges += 1
    if uploadQueue.lower() in existingLimiters:
        print("Limiter queue already exists: "+uploadQueue, flush=True)
    else:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_shaper_vinterface.php?pipe="+uploadLimiter+"&queue="+uploadLimiter+"&action=add", "enabled")
        clickBtn(None, None, "enabled", "ID")
        fillText(None, None, "newname", "ID", uploadQueue)
        selectByValueById(None, "mask", "srcaddress")
        clickBtn(None, None, "save", "ID", checkForStale =True)
        existingLimiters += " " + uploadQueue.lower()
        limiterChanges += 1



    if downloadLimiter.lower() in existingLimiters:
        print("Limiter already exists: "+downloadLimiter, flush=True)
    else:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_shaper_vinterface.php?pipe=new&action=add", "enabled")
        clickBtn(None, None, "enabled", "ID")
        fillText(None, None, "newname", "ID", downloadLimiter)
        BWType = WANDownloadSpeeds[index][-4:]
        Speed = WANDownloadSpeeds[index][:-4]
        fillText(None, None, "bandwidth0", "ID", Speed)
        if BWType == "MBPS":
            BWTypeSel = "Mb"
        if BWType == "KBPS":
            BWTypeSel = "Kb"
        selectByValueById(None, "bwtype0", BWTypeSel)
        clickBtn(None, None, "save", "ID", checkForStale =True)
        existingLimiters += " " + downloadLimiter.lower()
        limiterChanges += 1
    if downloadQueue.lower() in existingLimiters:
        print("Limiter queue already exists: "+downloadQueue, flush=True)
    else:
        ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_shaper_vinterface.php?pipe="+downloadLimiter+"&queue="+downloadLimiter+"&action=add", "enabled")
        clickBtn(None, None, "enabled", "ID")
        fillText(None, None, "newname", "ID", downloadQueue)
        selectByValueById(None, "mask", "dstaddress")
        clickBtn(None, None, "save", "ID", checkForStale =True)
        existingLimiters += " " + downloadQueue.lower()
        limiterChanges += 1
    continue
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_shaper_vinterface.php?pipe=new&action=add")
    clickBtn(None, None, "enabled", "ID")
    fillText(None, None, "newname", "ID", "Upload_"+WANInterfaceNames[index])
    BWType = WANUploadSpeeds[index][-4:]
    Speed = WANUploadSpeeds[index][:-4]
    fillText(None, None, "bandwidth0", "ID", Speed)
    if BWType == "MBPS":
        BWTypeSel = "Mb"
    if BWType == "KBPS":
        BWTypeSel = "Kb"
    selectByValueById(None, "bwtype0", BWTypeSel)
    clickBtn(None, None, "save", "ID", checkForStale =True)
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_shaper_vinterface.php?pipe="+"Upload_"+WANInterfaceNames[index]+"&queue="+"Upload_"+WANInterfaceNames[index]+"&action=add")
    clickBtn(None, None, "enabled", "ID")
    fillText(None, None, "newname", "ID", "Upload_"+WANInterfaceNames[index]+"_Queue")
    selectByValueById(None, "mask", "srcaddress")
    clickBtn(None, None, "save", "ID", checkForStale =True)



    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_shaper_vinterface.php?pipe=new&action=add")
    clickBtn(None, None, "enabled", "ID")
    fillText(None, None, "newname", "ID", "Download_"+WANInterfaceNames[index])
    BWType = WANDownloadSpeeds[index][-4:]
    Speed = WANDownloadSpeeds[index][:-4]
    fillText(None, None, "bandwidth0", "ID", Speed)
    if BWType == "MBPS":
        BWTypeSel = "Mb"
    if BWType == "KBPS":
        BWTypeSel = "Kb"
    selectByValueById(None, "bwtype0", BWTypeSel)
    clickBtn(None, None, "save", "ID", checkForStale =True)
    getUrl("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_shaper_vinterface.php?pipe="+"Download_"+WANInterfaceNames[index]+"&queue="+"Download_"+WANInterfaceNames[index]+"&action=add")
    clickBtn(None, None, "enabled", "ID")
    fillText(None, None, "newname", "ID", "Download_"+WANInterfaceNames[index]+"_Queue")
    selectByValueById(None, "mask", "dstaddress")
    clickBtn(None, None, "save", "ID", checkForStale =True)
if limiterChanges > 0:
    applyChangesBtn()
    waitForSucessDiv()
else:
    print("No limiter changes to apply.", flush=True)

existingFloatingRules = getExistingFloatingRules()
floatingRuleChanges = 0
for index in range(len(WANInterfaceIDs)):
    ruleDescr = "Limiter_"+WANInterfaceNames[index]
    if ruleDescr.lower() in existingFloatingRules:
        print("Limiter floating rule already exists: "+ruleDescr, flush=True)
        continue
    ensureOnPage("http://"+LANInterfaceIP+":"+LANInterfacePort+"/firewall_rules_edit.php?if=FloatingRules", "type")
    selectByValueById(None, "type", "match")
    selectByValueById(None, "interface[]", "lan")
    selectByValueById(None, "direction", "in")
    selectByValueById(None, "proto", "any")
    selectByValueById(None, "srctype", "lan")
    clickBtn(None, None, "dstnot", "ID")
    selectByValueById(None, "dsttype", "lan")
    clickBtn(None, None, "btnadvopts", "ID")
    selectByValueById(None, "gateway", WANGatewayNames[index])
    selectByValueById(None, "dnpipe", "Upload_"+WANInterfaceNames[index]+"_Queue")
    selectByValueById(None, "pdnpipe", "Download_"+WANInterfaceNames[index]+"_Queue")
    fillText(None, None, "descr", "ID", ruleDescr)
    clickBtn(None, None, "save", "ID", checkForStale =True)
    existingFloatingRules += " " + ruleDescr.lower()
    floatingRuleChanges += 1
if floatingRuleChanges > 0:
    applyChangesBtn()
    waitForSucessDiv()
else:
    print("No limiter floating rule changes to apply.", flush=True)
