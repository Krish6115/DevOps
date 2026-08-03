# Architecture

## Overview

This project uses a **layered architecture** to automate the full configuration of a pfSense router/firewall via its WebGUI — without any API or CLI access.

```
config.ini / vlan.ini / pxe.ini / vpn.ini
              ↓
         pf.xls / Google Sheets
              ↓
       libs/a_00_includes_*.py
         (Config, Driver, Data, Functions)
              ↓
       libs/a_01 … a_28_*.py
         (Automation Modules)
              ↓
      Selenium WebDriver (Firefox)
              ↓
       pfSense WebGUI (HTTP/HTTPS)
```

---

## Component Descriptions

### Configuration Layer

| File | Purpose |
|---|---|
| `config.ini` | Core network settings: WAN/LAN IPs, credentials, DNS, DHCP ranges, DynDNS |
| `vlan.ini` | VLAN definitions and associated firewall rules |
| `pxe.ini` | PXE Boot / TFTP server settings per DHCP scope |
| `vpn.ini` | OpenVPN tunnel definitions |

### Data Layer

| File | Purpose |
|---|---|
| `pf.xls` | Excel workbook with sheet-per-feature: users, firewall rules, aliases, DHCP mappings, RADIUS users/MACs, etc. |
| Google Sheets | Optional cloud alternative to `pf.xls` via the Sheets API |

The `libs/a_00_includes_datafetcher.py` module detects which source is available and loads data transparently.

### Foundation Layer (`libs/a_00_*.py`)

| Module | Purpose |
|---|---|
| `a_00_includes_config.py` | Reads `config.ini` and exposes all values as module-level variables |
| `a_00_includes_driver.py` | Initializes the Firefox WebDriver with a custom profile and GeckoDriver |
| `a_00_includes_datafetcher.py` | Reads tabular data from XLS or Google Sheets |
| `a_00_includes_functions.py` | Reusable Selenium helper functions used by all other modules |

### Automation Modules (`libs/a_01_*.py` → `libs/a_28_*.py`)

Each module is a self-contained Python script that:

1. Imports the foundation layer
2. Navigates to the relevant pfSense WebGUI page(s)
3. Detects existing configuration (idempotent — skips if already done)
4. Applies new configuration from the config file or Excel data
5. Saves and applies changes

Modules are executed sequentially by `main.py`.

### Config Parsers (`libs/vlan_config.py`, `pxe_config.py`, `vpn_config.py`)

These modules parse the feature-specific INI files (`vlan.ini`, `pxe.ini`, `vpn.ini`) and provide typed dataclasses with validation logic to the advanced modules (26–28).

### Monitoring Sub-system (`monitoring/`)

An independent, always-on monitoring framework that polls pfSense health metrics and sends alerts via configurable notification providers. It runs as a separate daemon process (cron or systemd) and does not require the Selenium automation to be running.

See `monitoring/README.md` for details.

---

## Idempotency

Every module checks for existing configuration before making changes. Running `main.py` a second time on an already-configured pfSense appliance is safe — it will detect and skip completed steps.

---

## Data Flow Example (Firewall Rules)

```
pf.xls [fw_rules sheet]
    ↓
fetchData("fw_rules")        ← a_00_includes_datafetcher.py
    ↓
Rows reversed (rules applied last-first for correct priority)
    ↓
For each rule:
    ensureOnPage("/firewall_rules_edit.php")
    selectInterface(), selectByTextOrValue()
    fillText() for source/destination
    clickBtn("save")
    waitForSucessDivAndButton()
    ↓
applyChangesBtn()            ← bulk apply at end
```
