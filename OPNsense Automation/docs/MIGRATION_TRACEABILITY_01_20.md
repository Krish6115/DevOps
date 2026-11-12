# Migration Traceability 01-20

This file extends the existing 01-13 traceability without replacing it.

## Added Scope

Modules 14-20 were added to the OPNsense composite runner in dry-run/read-only mode.

## Module Mapping

| Module | pfSense Source | OPNsense Implementation |
| --- | --- | --- |
| 14 | Service Watchdog Selenium | Monit API planner |
| 15 | Dynamic DNS Selenium | DDClient/Dynamic DNS capability detector |
| 16 | Wake-on-LAN Selenium | WOL capability detector and workbook planner |
| 17 | pfBlockerNG Selenium | NOT_APPLICABLE blocker; requires OPNsense-native replacement decision |
| 18 | Limiters/Floating Rules Selenium | Traffic shaper planner; blocked by missing bandwidth inputs |
| 19 | Aliases/Firewall/NAT Selenium | Non-destructive firewall planner; blocks stale interface references |
| 20 | Captive Portal Zone Selenium | Captive portal zone API planner |

## Safety Trace

- No production writes were performed.
- pfSense reference was read only.
- Workbook/input files were not modified.
- Modules 21+ were not implemented or modified.
- Global dry-run/read-only state is preserved.
