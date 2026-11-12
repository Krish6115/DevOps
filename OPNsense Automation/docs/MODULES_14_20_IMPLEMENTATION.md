# OPNsense Modules 14-20 Implementation

Date: 2026-09-11
Scope: Modules 14-20 only
pfSense reference: C:\Users\Admin\Desktop\pfSense_Installer\pfsense\Current_Script
OPNsense project: C:\Users\Admin\Desktop\Opnsense

## Executive Summary

Modules 14-20 have been implemented in the OPNsense project using the existing API-first architecture: `load_config`, `RunContext`, `ModuleResult`, central API client, DataFetcher, dry-run planning, read-only enforcement, redaction, and structured logging. No production writes were performed.

The implementation preserves Modules 01-13 exactly as safe baseline work: unresolved decisions remain unresolved, approval gates stay false, and production state is not modified just to force a green status.

## Execution Order

The composite order now covers 01-20:

01 -> 02 -> 03 -> 04 -> 05 -> 06 -> 09 -> 10 -> 07 -> 08 -> 11 -> 12 -> 13 -> 17 -> 20 -> 14 -> 15 -> 16 -> 18 -> 19

Reasoning:

- 17 pfBlocker is evaluated before Watchdog because Watchdog legacy data includes pfBlocker-related services.
- 20 Captive Portal Zone is evaluated before Watchdog because later captive portal modules depend on the zone existing.
- 14 Watchdog is after package/service-related modules so it can monitor configured services.
- 18 Limiters precedes 19 Firewall because Module 19 firewall rules may reference limiter queues.
- 19 remains last in this scope because it touches aliases, firewall rules, and NAT.

## Module 14 - Watchdog / Monit

- Legacy source: `a_14_watchdog.py`
- Legacy intent: add workbook services to pfSense Service Watchdog and enable notifications.
- OPNsense equivalent: Monit service monitoring.
- Input: workbook sheet `watchdogservices`.
- Live API: `/api/monit/settings/get`, `/api/monit/service/status` are LIVE_VERIFIED.
- Implementation: planner reads desired services, compares against current Monit/status payload text, returns CREATE/NO_OP decisions.
- Safety gate: `watchdog_approved` plus global `dry_run` and `api.read_only`.
- Current status: DRY_RUN_READY.
- Remaining work: controlled Monit schema write/read-back checkpoint before production writes.

## Module 15 - Dynamic DNS

- Legacy source: `a_15_DynDNS.py`
- Legacy intent: configure FreeDNS Dynamic DNS on WAN.
- OPNsense equivalent: DDClient/Dynamic DNS plugin if installed.
- Input: future verified Dynamic DNS config values.
- Live API: `/api/ddclient/settings/get` and `/api/dyndns/settings/get` returned 404 in the current firewall.
- Implementation: explicit dependency blocker; no guessed endpoint or Selenium fallback.
- Safety gate: `dyndns_approved` reserved.
- Current status: BLOCKED_DEPENDENCY.
- Remaining work: install/verify OPNsense DDClient/Dynamic DNS capability and capture schema.

## Module 16 - Wake-on-LAN

- Legacy source: `a_16_WOL.py`
- Legacy intent: create WOL host entries from workbook MAC/interface rows.
- OPNsense equivalent: WOL capability/plugin if present.
- Input: workbook sheet `WOLs`.
- Live API: `/api/wol/wol/search` and `/api/wol/settings/get` returned 404 in the current firewall.
- Implementation: planner reads workbook entries and blocks on missing API capability.
- Safety gate: `wol_approved` reserved.
- Current status: BLOCKED_DEPENDENCY.
- Remaining work: install/verify WOL package/API or approve a separate supported mechanism.

## Module 17 - pfBlockerNG

- Legacy source: `a_17_pfBlocker.py`
- Legacy intent: configure pfBlockerNG DNSBL, force update/reload, and cron list toggles.
- OPNsense equivalent: none directly. pfBlockerNG is pfSense-specific.
- Live API: Unbound API is reachable, but using it as a replacement would be a new DNSBL/blocklist design.
- Implementation: returns NOT_APPLICABLE with explicit explanation and no writes.
- Safety gate: `pfblocker_approved` reserved for any future approved replacement design.
- Current status: NOT_APPLICABLE.
- Remaining work: mentor decision for OPNsense-native DNSBL/blocklist replacement if desired.

## Module 18 - Limiters

- Legacy source: `a_18_limiters.py`
- Legacy intent: create upload/download limiters, queues, and floating rules per WAN.
- OPNsense equivalent: traffic shaper settings plus firewall rules.
- Input: WAN interface names and bandwidth speeds.
- Live API: `/api/trafficshaper/settings/get` is LIVE_VERIFIED.
- Implementation: planner builds intended limiter names and blocks if bandwidth inputs are missing.
- Safety gate: `limiters_approved` plus global safety.
- Current status: BLOCKED_INPUT_DATA.
- Remaining work: add verified WAN upload/download speeds to config/input, then perform controlled shaper schema write/read-back.

## Module 19 - Firewall Aliases / Rules / NAT

- Legacy source: `a_19_fwAliasesRulesNAT.py`
- Legacy intent: reset/create aliases, firewall rules, and NAT entries.
- OPNsense equivalent: firewall alias/filter/source NAT APIs.
- Inputs: workbook sheets `aliases`, `fw_rules`, `NATs`.
- Live API: `/api/firewall/alias/searchItem`, `/api/firewall/filter/searchRule`, `/api/firewall/source_nat/searchRule` are LIVE_VERIFIED.
- Implementation: non-destructive planner only; detects CREATE/NO_OP and blocks stale interface names.
- Safety gate: `firewall_approved` plus global safety.
- Current status: BLOCKED_INPUT_DATA.
- Remaining work: resolve workbook references to legacy interfaces such as `ADSL_8MBPS_AIRTEL`, `VDSL_40MBPS_AIRTEL`, and `ADSL_4MBPS_BSNL` before production write design.

## Module 20 - Captive Portal Zone

- Legacy source: `a_20_captivePortalZone.py`
- Legacy intent: create the captive portal zone required by later captive portal modules.
- OPNsense equivalent: captive portal zone settings.
- Input: default desired zone name `CaptivePortal` until a dedicated config key is approved.
- Live API: `/api/captiveportal/settings/searchZones`, `/api/captiveportal/settings/get` are LIVE_VERIFIED.
- Implementation: planner detects existing zone by name and returns CREATE/NO_OP/CONFLICT.
- Safety gate: `captive_portal_zone_approved` plus global safety.
- Current status: DRY_RUN_READY.
- Remaining work: controlled zone create/read-back checkpoint.

## Safety

- `dry_run = true`
- `api.read_only = true`
- All module approval gates false
- Production writes performed: 0
- pfSense reference modified: NO
- Workbook modified: NO
- Modules 21+ touched: NO
