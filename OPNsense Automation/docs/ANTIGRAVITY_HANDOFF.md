# Antigravity Handoff - OPNsense Migration Project

Generated: 2026-09-17
Audience: Antigravity / Gemini Pro engineer taking over code-building, debugging, verification, testing, and documentation.
Project path: `C:\Users\Admin\Desktop\Opnsense`
Reference path, read-only: `C:\Users\Admin\Desktop\pfSense_Installer\pfsense\Current_Script`

## Executive Summary

This project migrates the existing pfSense CE Selenium automation framework into an OPNsense CE 26.7 automation product.

Target product goal:

Fresh OPNsense installation plus bootstrap inputs plus `config.ini` plus Excel/Google Sheets data, executed through `composite_run.py`, should run Modules 01-25 and produce a fully provisioned OPNsense firewall.

The migration preserves the pfSense business intent while changing the implementation model from Selenium-first to API-first wherever OPNsense exposes a usable API. Selenium remains only for bootstrap/fallback workflows where API support is unavailable or unverified.

Current state: Modules 01-25 are structurally implemented or scaffolded. The project is not yet fully fresh-install production complete. Some modules are production verified, some are dry-run ready, and some are blocked by API schema gaps, package/plugin gaps, input data issues, or business decisions.

Latest regression result: `Ran 155 tests ... OK`.

## Hard Safety Rules

- Do not modify the pfSense reference project.
- Do not modify anything under the pfSense automation folder.
- Work only in `C:\Users\Admin\Desktop\Opnsense` unless explicitly told otherwise.
- Keep default safety state: `dry_run=true`, `api.enabled=true`, `api.read_only=true`, all write approval gates false.
- Never expose secret values.
- Never hardcode live UUIDs.
- Never treat HTTP 200 as success without read-back and semantic verification.
- Prefer API over Selenium for OPNsense.
- Verify unknown write schemas in isolated schema-verification phases before production writes.

## Secrets

Secrets are external bootstrap inputs and must not be committed.

| Variable | Purpose |
|---|---|
| `OPNSENSE_API_KEY` | OPNsense API key |
| `OPNSENSE_API_SECRET` | OPNsense API secret |
| `OPNSENSE_RADIUS_SECRET` | Canonical FreeRADIUS/Captive Portal shared secret |

`OPNSENSE_RADIUS_SECRET` is canonical. Do not randomly generate a replacement if missing; block and report.

## Known Environment

| Item | Current value |
|---|---|
| Firewall | OPNsense CE 26.7 |
| Management/API URL | `https://192.168.1.1` |
| LAN | `192.168.1.1/24` |
| WAN device | `vtnet0` |
| LAN device | `vtnet1` |
| OPT1 candidate | `vtnet2` |
| Gateway primary | `WAN_DHCP` |
| Gateway secondary | `OPT1_DHCP` |
| Business identity primary | `primary_wan_ipv4 -> WAN_DHCP` |
| Business identity secondary | `secondary_wan_airtel_ipv4 -> OPT1_DHCP` |

Use runtime gateway identity resolution. Do not hardcode gateway UUIDs.

## Important Files

| File | Purpose |
|---|---|
| `composite_run.py` | Runs modules in verified migration order and stops on fail/block statuses |
| `config.ini` | Main configuration, topology, package capabilities, safety gates |
| `pf_opn_xls.xls` | OPNsense workbook derived from legacy pfSense workbook |
| `libs/a_00_includes_functions.py` | RunContext, ModuleResult, API client, logging, redaction |
| `libs/a_00_includes_config.py` | Typed config loader, validation, env-secret resolution, approval gates |
| `libs/a_00_includes_datafetcher.py` | Excel/Google Sheets loader |
| `libs/a_00_includes_driver.py` | Selenium fallback support |
| `libs/gateway_identity.py` | Dynamic gateway identity resolution |
| `libs/schema_verification.py` | Controlled API schema verification helpers |
| `libs/freeradius_common.py` | Shared FreeRADIUS helpers |
| `tests/` | Regression tests, currently 155 passing |
| `docs/` | Audit, evidence, traceability, handoff documentation |

## Composite Execution Order

Current order in `composite_run.py`:

01, 02, 03, 04, 05, 06, 09, 10, 07, 08, 11, 12, 13, 17, 20, 14, 15, 16, 18, 19, 21, 22, 23, 24, 25.

This differs from the legacy numbering because DHCP/server dependencies, FreeRADIUS/Captive Portal dependencies, gateway dependencies, and package capability dependencies are different in OPNsense.

## Module Status Summary

| Category | Modules | Count |
|---|---|---:|
| Production verified or no-op complete | 01, 02, 05, 24 | 4 |
| Dry-run ready / controlled write pending | 03, 07, 08, 11, 12, 13, 14, 15, 20 | 9 |
| Blocked by schema, input, dependency, or platform limitation | 04, 06, 09, 10, 16, 18, 19, 21, 22, 23, 25 | 11 |
| Not applicable / replacement decision | 17 | 1 |

## Per-Module Facts

| Module | Purpose | Inputs | Outputs | Status | Main risk / next action |
|---:|---|---|---|---|---|
| 01 | Initial bootstrap/readiness detection | API credentials, base URL | Current setup/readiness result | Complete detector | True fresh first-login may need Selenium/bootstrap method |
| 02 | Basic system/interface/DNS settings | system, lan, wan, dns, gateway, interface mapping | Desired/current diff and controlled changes | Controlled implementation verified | Fresh install interface assignment needs explicit approval |
| 03 | Package capability installation | package capability config | Package plan/install result | Gate implemented, freeradius/ddclient installed | WOL unresolved; unavailable packages must stay disabled |
| 04 | Groups/users/privileges | users and privilege workbook sheets | Classified plan | BLOCKED_SCHEMA | Auth group/user write schema not verified; 23 unsafe privileges |
| 05 | Gateway groups | gateway identities and group definitions | Two gateway groups | Production verified | Preserve dynamic UUID resolution |
| 06 | Gateway monitor IPs | gateway monitor IP config | Monitor IP updates | Blocked | Dynamic gateway monitor persistence/schema unresolved |
| 07 | DNS Resolver / Unbound settings | DNS resolver config | Unbound settings | Dry-run ready | Avoid unrelated Unbound advanced changes |
| 08 | DNS host overrides | `dns_overrides` workbook | Host overrides | Dry-run ready | Identity is hostname+domain; collision validation required |
| 09 | DHCP server | dhcp config and LAN/interface state | DHCP scope/backend config | Blocked | Dnsmasq vs Kea backend decision unresolved |
| 10 | DHCP static mappings | `DHCPs` workbook | Static leases | Blocked | Workbook subnet conflicts with LAN; identity is MAC |
| 11 | FreeRADIUS base | freeradius config and secret env | Enable/logging/client | Dry-run ready | Requires canonical `OPNSENSE_RADIUS_SECRET` and approval |
| 12 | FreeRADIUS MACs | `freeradius_MACs` workbook | MAC auth entries | Depends on 11 | Duplicate MAC/password-source validation |
| 13 | FreeRADIUS users | `freeradius_users` workbook | RADIUS users | Depends on 11 | Password handling and duplicate users |
| 14 | Watchdog/Monit | `watchdogservices` workbook | Monit/service watch plan | Dry-run ready | Monit API exists; package not needed |
| 15 | Dynamic DNS | DDClient config/data | DDNS plan | Dry-run after ddclient install | Provider credential/schema validation pending |
| 16 | Wake-on-LAN | WOL workbook/package/API | WOL host config | Blocked | os-wol unavailable/non-persistent |
| 17 | pfBlocker replacement | Business policy | No direct config | Not applicable | Need replacement design if required |
| 18 | Limiters/shaping | Bandwidth policy | Shaper/limiter config | Blocked | Need authoritative bandwidth policy and OPNsense shaper mapping |
| 19 | Firewall aliases/rules/NAT | aliases, fw_rules, NATs workbook | Firewall policy | Blocked | Legacy interface/gateway/subnet references |
| 20 | Captive Portal zone | captive_portal config and RADIUS secret | Zone config plan | Dry-run ready | Depends on RADIUS and CP schema |
| 21 | Captive Portal MACs | captiveportal_MACs workbook | MAC allow/entries | Blocked | Depends on CP zone/API schema |
| 22 | Captive Portal IPs | captiveportal_ipaddrs workbook | IP allow/entries | Blocked | Depends on CP zone/API schema |
| 23 | Captive Portal settings | captive_portal config | Portal auth/settings | Blocked | Depends on Modules 11, 20, 21, 22 |
| 24 | Dashboard settings | dashboard/defaults | Safe pass/no-op | Complete | Low priority GUI preference only |
| 25 | Power restore | script/deploy config | Power restore install | Blocked | Needs verified file deployment/cron mechanism |

## Module 04 Latest Detail

Module 04 is the most important current blocker.

Observed facts:

- Live reads work.
- Privilege classification supports exact, broader, and no-equivalent categories.
- 23 unsafe/no-equivalent privilege mappings remain.
- Controlled write attempts found:
  - `/api/auth/group/add` with direct payload returned 500.
  - Removing `gid` still returned 500.
  - Empty add returned 200 but no UUID.
- No objects were created.
- Gate is `USER_MANAGER_WRITE_SCHEMA_VERIFIED=False`.

Do not proceed with production user/group writes until add/set/delete schema is proven with a disposable object and safe cleanup.

## API Endpoint Matrix

| Area | Endpoint group | Methods | Write? | Current status |
|---|---|---|---|---|
| System | status/system APIs | GET | No | Read-only auth validated |
| Interfaces | interface overview/search APIs | GET | No | vtnet mapping verified |
| Interface assignment | interface assignment APIs | GET/POST | Yes | Controlled only |
| Routing gateways | routing gateway APIs | GET/POST | Yes | Reads verified; monitor persistence unresolved |
| Gateway groups | `/api/routing/group_settings/add`, `set/{uuid}`, `del/{uuid}`, `reconfigure` | POST | Yes | Production verified for Module 05 |
| Firmware/packages | firmware/package APIs | GET/POST | Yes | Package gate implemented |
| Auth | `/api/auth/group/*`, user APIs | GET/POST | Yes | Write schema blocked |
| Unbound | settings and host override APIs | GET/POST | Yes | Dry-run ready |
| DHCP | Kea/Dnsmasq APIs | GET/POST | Yes | Backend decision unresolved |
| FreeRADIUS | plugin APIs | GET/POST | Yes | Plugin installed; base dry-run ready |
| Monit | Monit APIs | GET/POST | Yes | API exists; os-monit package not needed |
| DDClient | DDClient APIs | GET/POST | Yes | Plugin installed; write validation pending |
| Captive Portal | CP APIs | GET/POST | Yes | Zone dry-run ready; dependent modules pending |

## Package Notes

| Capability | Package/plugin | Current status |
|---|---|---|
| FreeRADIUS | `os-freeradius` | Installed |
| Dynamic DNS | `os-ddclient` | Installed |
| WOL | `os-wol` | Failed/non-persistent |
| Watchdog | Monit built-in/API | No package required |
| pfBlockerNG | None | No direct OPNsense equivalent |

Historical firmware issue: package database/core package health was inconsistent during migration. Do not assume package catalog health; verify before installs.

## Workbook Sheets Used

- `DHCPs`
- `freeradius_users`
- `freeradius_MACs`
- `captiveportal_ipaddrs`
- `captiveportal_MACs`
- `aliases`
- `NATs`
- `fw_rules`
- `wake_on_lan`
- `users`
- `usergroups_previliges`
- `watchdogservices`
- `WOLs`
- `dns_overrides`

Known workbook risks:

- DHCP mappings may still contain old `10.0.0.x` values.
- Firewall/NAT rows may contain pfSense interface/gateway names.
- Privileges require explicit OPNsense mapping decisions.

## Rollback Model

Rollback is object-scoped only.

Rollback is allowed only when:

- object was created by current run,
- object name and UUID are verified,
- object did not pre-exist,
- deleting it cannot affect unrelated production config.

If rollback safety cannot be proven, stop and report.

## Top 10 Blockers

1. Module 04 auth write schema not verified.
2. Module 04 has 23 unsafe privilege mappings.
3. Module 06 monitor IP persistence unresolved.
4. Module 09 DHCP backend decision unresolved.
5. Module 10 workbook DHCP data conflicts with LAN subnet.
6. Module 11 needs canonical `OPNSENSE_RADIUS_SECRET` for production write.
7. Module 16 WOL package/mechanism unresolved.
8. Module 18 needs bandwidth/shaper policy.
9. Module 19 needs firewall/NAT workbook normalization.
10. Modules 21-23 depend on Captive Portal and FreeRADIUS production validation.

## Testing

Run:

```powershell
cd C:\Users\Admin\Desktop\Opnsense
python -m unittest discover -s tests -q
```

Current result:

```text
Ran 155 tests in 0.307s
OK
```

## Recommended Next Step

Continue with Module 04 schema discovery and documentation. Do not perform broader production writes until Module 04 write schema and unsafe privilege decisions are resolved.
