# Module 06 Gateway Monitor Write Design

## Desired flow

DISCOVER -> RESOLVE GATEWAY -> READ GATEWAY MODEL -> DIFF MONITOR IP -> UPDATE ONLY IF NEEDED -> APPLY -> READ-BACK VERIFY

## Verified read paths

- `/api/routing/settings/search_gateway`
- `/api/routing/settings/get_gateway`

## Unverified write paths

- Gateway set/update path for dynamic gateways
- Routing reconfigure/apply path after monitor changes

## Safety rules

- Never delete gateways.
- Never recreate dynamic gateways.
- Preserve default gateway state.
- Preserve WAN/LAN/OPT1 connectivity.
- Block if gateway identity is missing or ambiguous.

## Current status

No live monitor IP write is implemented or attempted.
