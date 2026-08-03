# pfSense Automation using Selenium (Python)

> **Automate the complete configuration of a pfSense firewall/router via its WebGUI — no CLI, no API, just Selenium.**

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![Selenium](https://img.shields.io/badge/Selenium-4.x-green.svg)](https://www.selenium.dev/)
[![pfSense](https://img.shields.io/badge/pfSense-2.8.1-orange.svg)](https://www.pfsense.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Overview

This project provides a **fully automated, end-to-end configuration suite** for pfSense firewalls using Python and Selenium WebDriver. It was developed as part of learning infrastructure automation — turning a tedious, error-prone manual setup process into a repeatable, version-controlled script.

The automation covers the entire pfSense initial setup including interfaces, DNS, DHCP, user management, firewall rules, FreeRADIUS, captive portal, VLANs, VPN, and more — across **28 modular scripts** that can be run individually or as a complete pipeline.

> ⚠️ **Educational Purpose**: This project is intended as a learning resource and starting point. Review and adapt all configuration values thoroughly before use in any production environment.

---

## Features

| Module | Feature |
|---|---|
| 01 | Automated Initial Setup Wizard |
| 02 | System & Interface Configuration (WAN/LAN, DNS, Gateways) |
| 03 | Package Auto-Installation (FreeRADIUS, pfBlockerNG, Cron, Watchdog) |
| 04 | Groups & User Manager |
| 05 | Gateway Groups (failover / load balancing) |
| 06 | Gateway Monitor IP Assignment |
| 07 | DNS Resolver Configuration |
| 08 | DNS Host Overrides |
| 09 | DHCP Server Configuration |
| 10 | DHCP Static Mappings |
| 11 | FreeRADIUS Installation & Setup |
| 12 | FreeRADIUS MAC Authentication |
| 13 | FreeRADIUS User Management |
| 14 | Service Watchdog Configuration |
| 15 | Dynamic DNS (DynDNS / FreeDNS) |
| 16 | Wake-on-LAN |
| 17 | pfBlockerNG (DNS/IP blocking) |
| 18 | Traffic Limiters (bandwidth throttling) |
| 19 | Firewall Aliases, Rules & NAT (Port Forwards) |
| 20 | Captive Portal Zone |
| 21 | Captive Portal MAC Allowlist |
| 22 | Captive Portal IP Allowlist |
| 23 | Captive Portal Authentication Settings |
| 24 | Dashboard Widget Layout |
| 25 | Power Restore Script Deployment |
| 26 | VLAN Segmentation |
| 27 | DHCP PXE Boot Configuration |
| 28 | OpenVPN Automation |

**Bonus: Real-time Monitoring System** (`monitoring/`)
- Gateway, interface, service, disk, temperature, and bandwidth monitors
- Configurable alert providers: ntfy, email, Slack, Teams, SMS, webhook
- Plugin-based listener for automated remediation actions

---

## Folder Structure

```
pfsense-selenium-automation/
│
├── main.py                      # Orchestrator — runs all 28 modules in sequence
├── config.example.ini           # Copy to config.ini and fill in your values
├── vlan.example.ini             # VLAN definitions example
├── pxe.example.ini              # PXE Boot settings example
├── vpn.example.ini              # VPN tunnel definitions example
├── credentials.example.json     # Google Sheets OAuth2 template
├── requirements.txt
├── .gitignore
├── LICENSE
│
├── libs/                        # All automation modules
│   ├── a_00_includes_config.py       # Config loader
│   ├── a_00_includes_driver.py       # Selenium WebDriver setup
│   ├── a_00_includes_datafetcher.py  # XLS / Google Sheets data loader
│   ├── a_00_includes_functions.py    # Shared helper functions
│   ├── a_01_initialWizardSetup.py
│   ├── a_02_basicSettings.py
│   ├── ...
│   ├── a_28_vpnAutomation.py
│   ├── vlan_config.py           # VLAN INI parser
│   ├── pxe_config.py            # PXE INI parser
│   └── vpn_config.py            # VPN INI parser
│
├── monitoring/                  # Independent monitoring daemon
│   ├── monitor_gateway.py
│   ├── monitor_interface.py
│   ├── monitor_service.py
│   ├── monitor_disk.py
│   ├── monitor_temperature.py
│   ├── monitor_bandwidth.py
│   ├── notification.py
│   ├── notification.ini         # Monitoring config (edit notification providers here)
│   └── README.md                # Monitoring sub-system documentation
│
├── assets/
│   └── captive_portal/          # Captive portal login page HTML/CSS/JS templates
│
├── scripts/
│   └── extract_pfsense_html_reference.py   # Utility: extract pfSense page element IDs
│
├── sample_data/
│   └── pf_sample.xlsx           # Demo Excel workbook with sheet structure and sample rows
│
└── docs/
    ├── Architecture.md          # System architecture overview
    └── Workflow.md              # Per-module execution workflow
```

---

## Architecture

```
config.ini / vlan.ini / pxe.ini / vpn.ini
                  ↓
           pf.xls / Google Sheets
                  ↓
      libs/a_00_includes_*.py  (foundation layer)
                  ↓
      libs/a_01 … a_28_*.py   (automation modules)
                  ↓
        Selenium WebDriver (Firefox + GeckoDriver)
                  ↓
           pfSense WebGUI (HTTP)
```

See [docs/Architecture.md](docs/Architecture.md) for a detailed breakdown.

---

## Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.8+ | Core scripting language |
| Selenium 4.x | Browser automation |
| Mozilla Firefox | Target browser |
| GeckoDriver | Firefox WebDriver bridge |
| ConfigParser | INI file parsing |
| xlrd / openpyxl | Excel file reading |
| Google Sheets API | Optional cloud data source |
| pfSense 2.8.1 | Target firewall platform |

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Krish6115/DevOps.git
cd DevOps
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Download GeckoDriver

Download the latest GeckoDriver from:
https://github.com/mozilla/geckodriver/releases

Place `geckodriver.exe` (Windows) in the project root, or inside a folder named `geckodriver-v<version>-win64/`.

### 4. Configure `config.ini`

```bash
cp config.example.ini config.ini
```

Open `config.ini` and fill in your network values:

```ini
LANInterfaceIP = 192.168.1.1
LANInterfacePort = 80
adminUsername = admin
adminPassword = your_pfsense_password
DNSServers = 8.8.8.8, 8.8.4.4
; ... etc
```

### 5. Configure Advanced Feature INI Files (Optional)

```bash
cp vlan.example.ini vlan.ini
cp pxe.example.ini pxe.ini
cp vpn.example.ini vpn.ini
```

Edit each file to match your network topology.

### 6. Prepare the Excel Data File

Copy `sample_data/pf_sample.xlsx` to the project root as `pf.xls`:

```bash
cp sample_data/pf_sample.xlsx pf.xls
```

Then populate each sheet with your data. See [docs/Workflow.md](docs/Workflow.md) for column layouts.

### 7. (Optional) Set Up Google Sheets

If you prefer to use Google Sheets as the data source:

1. Create a Google Cloud project and enable the Sheets API
2. Download OAuth2 credentials:
   ```bash
   cp credentials.example.json credentials.json
   # Fill in your client_id and client_secret
   ```
3. Replace `YOUR_SPREADSHEET_ID` in `libs/a_00_includes_datafetcher.py` with your spreadsheet ID
4. On first run, a browser window will open for authentication — a `token.pickle` file will be saved locally

---

## Usage

Ensure pfSense is accessible at the IP and port configured in `config.ini`, then run:

```bash
python main.py
```

Firefox will open and the automation will run through all 28 modules sequentially. Progress is printed to the console.

### Running a Single Module

To run only a specific module (e.g. for debugging):

```python
from libs.a_00_includes_config import *
from libs.a_00_includes_driver import *
from libs.a_00_includes_functions import *

getUrl("http://" + LANInterfaceIP + ":" + LANInterfacePort + "/")
loginToWebGUI(adminUsername, adminPassword, True)

from libs.a_10_dhcpMappings import *  # Run only DHCP mappings

driver.quit()
```

---

## Monitoring

The `monitoring/` directory contains an independent real-time monitoring daemon for pfSense. It does **not** require Selenium.

Configure alert providers in `monitoring/notification.ini`, then run individual monitors:

```bash
# Monitor gateway status
python -m monitoring.monitor_gateway

# Monitor service health
python -m monitoring.monitor_service
```

See [monitoring/README.md](monitoring/README.md) for full documentation.

---

## Notes

- **Test on a VM first.** Always validate configuration changes on a test pfSense VM before deploying to production.
- **Idempotent design.** Re-running `main.py` on an already-configured appliance is safe — modules detect existing settings and skip completed steps.
- **pfSense version.** Tested against pfSense 2.8.1. Minor UI differences in other versions may require XPath adjustments.
- **Firefox compatibility.** Newer Firefox releases may require an updated GeckoDriver. Always match versions.
- **Timing.** Some modules include `time.sleep()` calls to handle pfSense page reloads. Do not reduce these without thorough testing.

---

## Screenshots

> Screenshots placeholder — add screenshots to `docs/screenshots/` and link them here.

---

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-improvement`)
3. Commit your changes (`git commit -m 'feat: add my improvement'`)
4. Push the branch (`git push origin feature/my-improvement`)
5. Open a Pull Request

---

## License

This project is licensed under the [MIT License](LICENSE).
