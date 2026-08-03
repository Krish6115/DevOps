"""
pfSense Selenium Automation — Main Entry Point

This script orchestrates all 28 automation modules in sequence.
Each module is idempotent: re-running it on an already-configured pfSense
instance will detect existing settings and skip redundant changes.

Usage:
    1. Copy config.example.ini to config.ini and fill in your values.
    2. Place pf.xls (or pf_sample.xlsx renamed to pf.xls) in this directory.
    3. Run:  python main.py

The script opens Firefox, logs into the pfSense WebGUI, and executes
all configuration modules end-to-end.
"""

from libs.a_00_includes_config import *
from libs.a_00_includes_datafetcher import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *


# Navigate to the pfSense WebGUI and log in
getUrl("http://" + LANInterfaceIP + ":" + LANInterfacePort + "/")
loginToWebGUI(adminUsername, adminPassword, True)

# --- Core Setup ---
from libs.a_01_initialWizardSetup import *
from libs.a_02_basicSettings import *
from libs.a_03_installPackages import *
from libs.a_04_groupsAndUserManager import *
from libs.a_05_createGatewayGroups import *
from libs.a_06_addGatewayMonitorIPs import *

# --- Network Services ---
from libs.a_09_dhcpServer import *
from libs.a_10_dhcpMappings import *
from libs.a_07_DNSResolver import *
from libs.a_08_DNSOverrides import *

# --- Authentication ---
from libs.a_11_freeRadius import *
from libs.a_12_freeRadiusMAC import *
from libs.a_13_freeRadiusUsers import *

# --- Content Filtering & Blocking ---
from libs.a_17_pfBlocker import *

# --- Captive Portal ---
from libs.a_20_captivePortalZone import *
from libs.a_21_captivePortalMAC import *
from libs.a_22_captivePortalIP import *
from libs.a_23_captivePortalSettings import *

# --- Monitoring & Maintenance ---
from libs.a_14_watchdog import *

# --- Additional Features ---
from libs.a_15_DynDNS import *
from libs.a_16_WOL import *
from libs.a_18_limiters import *
from libs.a_19_fwAliasesRulesNAT import *

# --- Advanced Networking ---
from libs.a_26_vlanSegmentation import *
from libs.a_27_dhcpPxeBoot import *
from libs.a_28_vpnAutomation import *

# --- Final Steps ---
from libs.a_24_dashboardSettings import *
from libs.a_25_installPowerRestore import *

# Gracefully close the browser
try:
    driver.quit()
except Exception:
    pass
