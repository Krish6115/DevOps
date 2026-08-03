"""
a_00_includes_config — Load and expose all configuration values from config.ini.

This module reads config.ini once and exposes every setting as a module-level
variable so that all other modules can simply do:
    from libs.a_00_includes_config import *
"""

import re
import configparser

try:
    config
except NameError:
    config = configparser.ConfigParser()
    config.read('config.ini')

    WANInterfaceIDs = re.split(r'[,\s]\s*', config['DEFAULT']['WANInterfaceID'])
    WANInterfaceNames = re.split(r'[,\s]\s*', config['DEFAULT']['WANInterfaceName'])
    WANInterfaceIPs = re.split(r'[,\s]\s*', config['DEFAULT']['WANInterfaceIP'])
    WANInterfaceSubnetBitCounts = re.split(r'[,\s]\s*', config['DEFAULT']['WANInterfaceSubnetBitCount'])

    WANDownloadSpeeds = re.split(r'[,\s]\s*', config['DEFAULT']['WANDownloadSpeed'])
    WANUploadSpeeds = re.split(r'[,\s]\s*', config['DEFAULT']['WANUploadSpeed'])

    WANGatewayNames = re.split(r'[,\s]\s*', config['DEFAULT']['WANGatewayName'])
    WANGatewayIPs = re.split(r'[,\s]\s*', config['DEFAULT']['WANGatewayIP'])
    WANGatewayMonitorIPs = re.split(r'[,\s]\s*', config['DEFAULT']['WANGatewayMonitorIP'])

    GatewayGroupNames = re.split(r'[,\s]\s*', config['DEFAULT']['GatewayGroupName'])
    GatewayGroupSeqs = re.split(r'[,\s]\s*', config['DEFAULT']['GatewayGroupSeq'])

    LANInterfaceID = config['DEFAULT']['LANInterfaceID']
    LANInterfaceIP = config['DEFAULT']['LANInterfaceIP']
    LANInterfaceSubnetBitCount = config['DEFAULT']['LANInterfaceSubnetBitCount']
    LANInterfacePort = config['DEFAULT']['LANInterfacePort']

    DHCPStartingRange = config['DEFAULT']['DHCPStartingRange']
    DHCPEndingRange = config['DEFAULT']['DHCPEndingRange']
    DNSServers = re.split(r'[,\s]\s*', config['DEFAULT']['DNSServers'])

    adminUsername = config['DEFAULT']['adminUsername']
    adminPassword = config['DEFAULT']['adminPassword']

    dynamicDNSHost = config['DEFAULT']['dynamicDNSHost']
    dynamicDNSEmail = config['DEFAULT']['dynamicDNSEmail']
    dynamicDNSPassword = config['DEFAULT']['dynamicDNSPassword']
    dynamicDNSKey = config['DEFAULT']['dynamicDNSKey']

    CaptivePortalZoneName = config['DEFAULT']['CaptivePortalZoneName']
    CaptivePortalPassword = config['DEFAULT']['CaptivePortalPassword']

    PackagesToInstall = re.split(r'[,\s]\s*', config['DEFAULT']['PackagesToInstall'])

    # For Module 25 - Power Restore script deployment
    INIFilename = config['DEFAULT']['INIFilename']
    ShellScriptName = config['DEFAULT']['ShellScriptName']
    HomeDirectory = config['DEFAULT']['HomeDirectory']
    LogsDirectory = config['DEFAULT']['LogsDirectory']
    EmailDirectory = config['DEFAULT']['EmailDirectory']
