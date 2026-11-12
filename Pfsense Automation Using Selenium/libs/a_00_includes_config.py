import re
import configparser

try:
    config
except NameError:
    config = configparser.ConfigParser()
    config.read('config.ini')

    # DiskName =
    # PartitionSizeForPfsense = (1 GB = 2097152 SECTORS)

    WANInterfaceIDs = re.split(r'[,\s]\s*', config['DEFAULT']['WANInterfaceID']) # WANInterfaceID = WAN, OPT1, OPT2
    WANInterfaceNames = re.split(r'[,\s]\s*', config['DEFAULT']['WANInterfaceName'])
    WANInterfaceIPs = re.split(r'[,\s]\s*', config['DEFAULT']['WANInterfaceIP']) # WANInterfaceIP = 192.168.21.2, 192.168.31.2, 192.168.10.2
    WANInterfaceSubnetBitCounts = re.split(r'[,\s]\s*', config['DEFAULT']['WANInterfaceSubnetBitCount']) # WANSubnetBitCount = 24, 24, 24

    WANDownloadSpeeds = re.split(r'[,\s]\s*', config['DEFAULT']['WANDownloadSpeed'])
    WANUploadSpeeds = re.split(r'[,\s]\s*', config['DEFAULT']['WANUploadSpeed'])

    WANGatewayNames = re.split(r'[,\s]\s*', config['DEFAULT']['WANGatewayName'])
    WANGatewayIPs = re.split(r'[,\s]\s*', config['DEFAULT']['WANGatewayIP']) # WANGatewayIP = 192.168.21.1, 192.168.31.1, 192.168.10.1
    WANGatewayMonitorIPs = re.split(r'[,\s]\s*', config['DEFAULT']['WANGatewayMonitorIP']) # WANGatewayMonitorIP = 59.95.160.1, 8.8.4.4, 4.2.2.2

    GatewayGroupNames = re.split(r'[,\s]\s*', config['DEFAULT']['GatewayGroupName']) # GatewayGroupName = 8MAIRTEL_Th_40MAIRTEL_Th_4MBSNL, 40MAIRTEL_Th_8MAIRTEL_Th_4MBSNL
    GatewayGroupSeqs = re.split(r'[,\s]\s*', config['DEFAULT']['GatewayGroupSeq']) # GatewayGroupSeq = 123, 213

    LANInterfaceID = config['DEFAULT']['LANInterfaceID'] # LANInterfaceID = LAN
    LANInterfaceIP = config['DEFAULT']['LANInterfaceIP'] # LANIPAddress = config['DEFAULT']['LANIPAddress']
    LANInterfaceSubnetBitCount = config['DEFAULT']['LANInterfaceSubnetBitCount'] # LANInterfaceSubnetBitCount = 24
    LANInterfacePort = config['DEFAULT']['LANInterfacePort'] # LANInterfacePort = 8000

    DHCPStartingRange = config['DEFAULT']['DHCPStartingRange']
    DHCPEndingRange = config['DEFAULT']['DHCPEndingRange']
    DNSServers = re.split(r'[,\s]\s*', config['DEFAULT']['DNSServers']) # DNSServers = 8.8.4.4, 4.2.2.2

    adminUsername = config['DEFAULT']['adminUsername'] # adminUsername = admin
    adminPassword = config['DEFAULT']['adminPassword'] # adminPassword = 9829012834

    dynamicDNSHost = config['DEFAULT']['dynamicDNSHost'] 
    dynamicDNSEmail = config['DEFAULT']['dynamicDNSEmail'] 
    dynamicDNSPassword = config['DEFAULT']['dynamicDNSPassword'] # dynamicDNSPassword = 9829012834
    dynamicDNSKey = config['DEFAULT']['dynamicDNSKey'] # dynamicDNSKey = TmVtUTNIUkdpbzNFeTBOWmtKRDhRSXFNOjE3MDA5MTA5

    CaptivePortalZoneName = config['DEFAULT']['CaptivePortalZoneName']
    CaptivePortalPassword = config['DEFAULT']['CaptivePortalPassword']

    PackagesToInstall = re.split(r'[,\s]\s*', config['DEFAULT']['PackagesToInstall']) # PackagesToInstall = freeradius3, cron, service_watchdog, pfblockerng

    # For powerrestore only
    INIFilename = config['DEFAULT']['INIFilename']
    ShellScriptName = config['DEFAULT']['ShellScriptName']
    HomeDirectory = config['DEFAULT']['HomeDirectory']
    LogsDirectory = config['DEFAULT']['LogsDirectory']
    EmailDirectory = config['DEFAULT']['EmailDirectory']

    """
    AllowedSubnetIP =
    CustomBlockList =
    """
