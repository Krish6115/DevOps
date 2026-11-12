# Module Dependency Graph - Interface and Gateway Chain

Date: 2026-09-01
Mode: read-only analysis

## Source Chain

```text
config.ini / pf.xls
  -> a_00_includes_config.py / datafetcher
  -> Module 02 Basic Settings
  -> interface assignment and interface configuration
  -> dynamic/static gateway discovery
  -> Module 06 Gateway Monitor IPs
  -> Module 05 Gateway Groups
  -> Modules 18/19 policy routing, limiters, firewall rules, NAT
  -> monitoring gateway/interface checks
```

## Module Dependencies

| Module | Consumes | Produces | Dependency Risk |
|---|---|---|---|
| 02 Basic Settings | WAN/OPT/LAN config, gateway config | configured interfaces, baseline gateways | high; first writer |
| 05 Gateway Groups | `WANGatewayNames`, `GatewayGroupSeq` | gateway groups | blocked until all gateways exist |
| 06 Gateway Monitor IPs | `WANGatewayNames`, `WANGatewayMonitorIPs` | gateway monitor IPs | blocked until gateways/edit path exist |
| 15 Dynamic DNS | WAN/interface identity | DDNS config | depends on interface mapping |
| 18 Limiters | WAN names/speeds/gateways | limiters and floating rules | depends on gateway names and interfaces |
| 19 Firewall Aliases/Rules/NAT | workbook aliases/rules/NAT, interfaces, gateways/groups | policy routing and NAT | depends on completed gateway groups and limiter queues |

## Required Safe Order for OPNsense Write Phase

1. Module 01 read/API readiness.
2. Module 02 interface assignment/configuration design.
3. Assign/configure OPT1 only after write path verification.
4. Rediscover gateways.
5. Gateway monitor IP configuration.
6. Gateway group creation.
7. Downstream policy modules.

## Current Blocker

Live OPNsense has no `opt1` logical interface and no `FIBER_40MBPS_AIRTEL_DHCP` gateway. This blocks gateway group, monitor IP, limiter, NAT, and policy routing migration until a safe interface/gateway write path is verified.
