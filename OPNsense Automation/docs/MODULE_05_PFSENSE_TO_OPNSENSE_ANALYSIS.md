# Module 05 - pfSense to OPNsense Analysis

## pfSense behavior

Reference file: `pfsense/Current_Script/libs/a_05_createGatewayGroups.py`.

The original module creates or updates gateway groups using `GatewayGroupName`, `GatewayGroupSeq`, and `WANGatewayNames` from config.ini. It sets each gateway tier and sets trigger to `down`.

## Business purpose

Gateway groups provide failover or priority routing across multiple WAN links.

## Inputs

- Gateway group names
- Gateway tier sequences
- Gateway identities
- Live gateway objects created/discovered earlier

## Outputs

Gateway groups used by firewall rules and policy routing.

## Dependencies

Depends on Module 02 because gateway groups cannot be built until WAN and OPT1 runtime gateways exist.

## OPNsense equivalent

OPNsense routing API exposes live gateway search through `/api/routing/settings/search_gateway`. Live gateway group CRUD endpoint was not verified during this checkpoint.

## Identity strategy

Gateway names are resolved by business identity, not legacy pfSense runtime name:

- `primary_wan_ipv4` resolves to live `WAN_DHCP`
- `secondary_wan_airtel_ipv4` resolves to live `OPT1_DHCP`

## Dry-run behavior

Module 05 resolves required gateways and builds desired gateway group plans without writing.

## Write approval requirement

Gateway group writes require `dry_run=false`, `api.read_only=false`, `gateway_group_approved=true`, verified write endpoint, and read-back verification.

## Rollback considerations

Gateway group rollback must never delete operator-managed groups. It may only revert managed fields for groups created or tagged by automation after a captured pre-state.
