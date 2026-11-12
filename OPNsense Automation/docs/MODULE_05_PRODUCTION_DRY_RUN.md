# Module 05 Production Dry-Run

## pfSense Desired Behavior
Legacy Module 05 opens `system_gateway_groups_edit.php`, creates gateway groups from `GatewayGroupName`, assigns each WAN gateway to tiers from `GatewayGroupSeq`, sets trigger `down`, saves, and applies changes.

Source values from pfSense `config.ini`:
- Gateway groups: `100MTATA_Th_40MAIRTEL`, `40MAIRTEL_Th_100MTATA`
- Gateway sequences: `12`, `21`
- Trigger: `down` / Member Down
- Packet-loss thresholds: `UNKNOWN` / not configured in Module 05
- Latency thresholds: `UNKNOWN` / not configured in Module 05
- Pool behavior: default / no load-balance pool option configured

## OPNsense Desired State
### 100MTATA_Th_40MAIRTEL
- Trigger: `down`
- Tier fields: `{"item": "WAN_DHCP", "item2": "OPT1_DHCP"}`
- Payload: `{"gateway_group": {"descr": "Managed by OPNsense automation Module 05", "item": "WAN_DHCP", "item2": "OPT1_DHCP", "item3": "", "item4": "", "item5": "", "name": "100MTATA_Th_40MAIRTEL", "poolopts": "", "trigger": "down"}}`

### 40MAIRTEL_Th_100MTATA
- Trigger: `down`
- Tier fields: `{"item": "OPT1_DHCP", "item2": "WAN_DHCP"}`
- Payload: `{"gateway_group": {"descr": "Managed by OPNsense automation Module 05", "item": "OPT1_DHCP", "item2": "WAN_DHCP", "item3": "", "item4": "", "item5": "", "name": "40MAIRTEL_Th_100MTATA", "poolopts": "", "trigger": "down"}}`

## Gateway Identity Mappings
- `primary_wan_ipv4` -> `WAN_DHCP` / UUID `WAN_DHCP` / interface `wan` / status `Online`
- `secondary_wan_airtel_ipv4` -> `OPT1_DHCP` / UUID `OPT1_DHCP` / interface `opt1` / status `Online`

## Current Gateway Groups
- Count: `0`
- None

## Exact Diff
- `100MTATA_Th_40MAIRTEL`: `CREATE`
- `40MAIRTEL_Th_100MTATA`: `CREATE`

## API Operations
- Create: `POST /api/routing/group_settings/add`
- Update: `POST /api/routing/group_settings/set/{uuid}`
- Apply: `POST /api/routing/group_settings/reconfigure`
- Verify: `GET /api/routing/group_settings/search`

## Approval Gate
- Allowed: `False`
- Reasons: `dry_run is enabled, api.read_only is enabled, gateway_group_approved is false`

## Verification Strategy
Future production write must run `write -> reconfigure -> read-back -> verify`, and must verify group name, UUID, trigger, tiers, gateway members, and gateway presence.

## Rollback Strategy
- Create failure: delete only the newly-created UUID after UUID/name verification.
- Update failure: restore captured previous config only after UUID/name verification.
- Reconfigure failure: stop and require routing review.
- Read-back failure: classify as partial success and block dependent modules.

## Known Risks
- Production gateway-group writes intentionally remain disabled.
- Gateway groups can affect policy routing when later referenced by firewall rules.
- No packet-loss or latency thresholds were found in legacy Module 05; trigger remains `down` only.
