"""
Create a sanitized sample Excel workbook (pf_sample.xlsx) with demo data.
All addresses use RFC-5737 documentation ranges and example.com domains.

Run this script once:
    python scripts/create_sample_xlsx.py
"""

import os
import sys

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
except ImportError:
    print("openpyxl not installed. Run: pip install openpyxl")
    sys.exit(1)

OUTPUT_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sample_data", "pf_sample.xlsx")

HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="2B5797")
HEADER_ALIGN = Alignment(horizontal="center")


def style_header(ws):
    for cell in ws[1]:
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGN
        if cell.value:
            ws.column_dimensions[cell.column_letter].width = max(len(str(cell.value)) + 4, 12)


def add_sheet(wb, name, headers, rows):
    ws = wb.create_sheet(name)
    ws.append(headers)
    for row in rows:
        ws.append(row)
    style_header(ws)
    return ws


wb = Workbook()
wb.remove(wb.active)  # Remove default sheet

# users
add_sheet(wb, "users",
    ["sno", "username", "password", "groups", "fullname"],
    [
        [1, "netadmin", "SecurePass@123", "Network Admins", "Network Administrator"],
        [2, "helpdesk", "HelpDesk@456", "Help Desk", "Help Desk User"],
    ]
)

# usergroups_previliges
add_sheet(wb, "usergroups_previliges",
    ["sno", "groupname", "privilege"],
    [
        [1, "Network Admins", "WebCfg - All Pages"],
        [2, "Network Admins", "User - System - Shell account access"],
        [3, "Help Desk", "WebCfg - Status: Dashboard"],
        [4, "Help Desk", "WebCfg - Status: System Logs"],
    ]
)

# dns_overrides
add_sheet(wb, "dns_overrides",
    ["sno", "host", "domain", "ip"],
    [
        [1, "router", "example.local", "192.168.1.1"],
        [2, "fileserver", "example.local", "192.168.1.10"],
        [3, "printer", "example.local", "192.168.1.20"],
    ]
)

# DHCPs (static mappings)
add_sheet(wb, "DHCPs",
    ["sno", "mac", "ip", "hostname", "description", "group"],
    [
        [1, "AA:BB:CC:DD:EE:01", "192.168.1.10", "fileserver", "File Server", "servers"],
        [2, "AA:BB:CC:DD:EE:02", "192.168.1.20", "printer01", "Office Printer", "devices"],
        [3, "AA:BB:CC:DD:EE:03", "192.168.1.30", "camera01", "IP Camera 1", "cameras"],
    ]
)

# aliases
add_sheet(wb, "aliases",
    ["sno", "name", "type", "description", "ipaddresses", "valueDescrs"],
    [
        [1, "RFC1918_Private", "Network(s)", "RFC1918 Private Ranges", "10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16", "Class A, Class B, Class C"],
        [2, "DNS_Servers", "Host(s)", "Public DNS Servers", "8.8.8.8, 8.8.4.4, 1.1.1.1", "Google DNS 1, Google DNS 2, Cloudflare"],
        [3, "LAN_Servers", "Network(s)", "Internal Server Subnet", "192.168.1.0/24", "LAN Network"],
    ]
)

# fw_rules
add_sheet(wb, "fw_rules",
    ["sno", "action", "interface", "protocol", "src_invt", "src_type", "src_addr",
     "src_port", "dst_invt", "dst_type", "dst_addr", "dst_port", "gateway", "inpipe", "outpipe", "description"],
    [
        [1, "Pass", "LAN", "any", "No", "any", "", "", "No", "any", "", "", "", "", "", "Default allow LAN to any"],
        [2, "Pass", "WAN", "TCP/UDP", "No", "any", "", "", "No", "single host or alias", "192.168.1.10", "80,443", "", "", "", "Allow inbound web to server"],
        [3, "Block", "LAN", "any", "No", "RFC1918_Private", "", "", "No", "any", "", "", "", "", "", "Block RFC1918 from guest"],
    ]
)

# NATs
add_sheet(wb, "NATs",
    ["sno", "interface", "protocol", "src_type", "src_addr", "src_port",
     "dst_type", "dst_addr", "dst_port", "nat_ip", "nat_port", "description"],
    [
        [1, "WAN", "TCP", "any", "", "", "any", "", "80", "192.168.1.10", "80", "HTTP to Web Server"],
        [2, "WAN", "TCP", "any", "", "", "any", "", "443", "192.168.1.10", "443", "HTTPS to Web Server"],
    ]
)

# freeradius_MACs
add_sheet(wb, "freeradius_MACs",
    ["sno", "mac", "ip", "shortname", "description", "password", "group", "bandwidth_down", "bandwidth_up"],
    [
        [1, "AA:BB:CC:11:22:33", "192.168.1.50", "device01", "Demo Device 1", "mac_password", "devices", "10240", "5120"],
        [2, "AA:BB:CC:44:55:66", "192.168.1.51", "device02", "Demo Device 2", "mac_password", "devices", "10240", "5120"],
    ]
)

# freeradius_users
add_sheet(wb, "freeradius_users",
    ["sno", "username", "password", "ip", "group", "description", "bandwidth_down", "bandwidth_up", "simultaneous_use", "expiry", "disabled"],
    [
        [1, "user01", "UserPass@1", "0.0.0.0", "staff", "Staff User 1", "20480", "10240", "1", "", ""],
        [2, "user02", "UserPass@2", "0.0.0.0", "staff", "Staff User 2", "20480", "10240", "1", "", ""],
    ]
)

# captiveportal_MACs
add_sheet(wb, "captiveportal_MACs",
    ["sno", "mac", "description", "bandwidth_down", "bandwidth_up"],
    [
        [1, "AA:BB:CC:77:88:99", "Reception Kiosk", "", ""],
    ]
)

# captiveportal_ipaddrs
add_sheet(wb, "captiveportal_ipaddrs",
    ["sno", "ip", "description", "bandwidth_down", "bandwidth_up"],
    [
        [1, "192.168.1.1", "pfSense Gateway", "", ""],
    ]
)

# watchdogservices
add_sheet(wb, "watchdogservices",
    ["sno", "service"],
    [
        [1, "dhcpd"],
        [2, "unbound"],
        [3, "radiusd"],
    ]
)

# WOLs
add_sheet(wb, "WOLs",
    ["sno", "interface", "mac", "description"],
    [
        [1, "LAN", "AA:BB:CC:DD:FF:01", "Office Desktop 1"],
        [2, "LAN", "AA:BB:CC:DD:FF:02", "Office Desktop 2"],
    ]
)

wb.save(OUTPUT_PATH)
print(f"Sample workbook created: {OUTPUT_PATH}")
