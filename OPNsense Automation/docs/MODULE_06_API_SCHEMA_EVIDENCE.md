# Module 06 API Schema Evidence - Gateway Monitor IPs

## Scope

Module 06 verifies how OPNsense represents gateway monitor IP settings. Production gateways `WAN_DHCP` and `OPT1_DHCP` were not modified.

## Evidence Sources

- Official OPNsense API reference: `https://docs.opnsense.org/development/api.html`
- Official routing API documentation: `https://docs.opnsense.org/development/api/core/routing.html`
- OPNsense source/model reference: `OPNsense/Routing/Gateways.xml`
- Live read-only API samples saved under `docs/api_samples/`.

## READ PATH

Endpoint: `/api/routing/settings/search_gateway`

Method: `GET` verified live.

Endpoint: `/api/routing/settings/get_gateway`

Method: `GET` verified live. Returned `gateway_item` template.

Endpoint: `/api/routing/settings/get_gateway/WAN_DHCP`

Method: `GET` verified live. Returned `gateway_item` with `name=WAN_DHCP`, selected interface `wan`, `ipprotocol=inet`, empty `monitor`, and `monitor_disable=1`.

Endpoint: `/api/routing/settings/get_gateway/OPT1_DHCP`

Method: `GET` verified live. Returned `gateway_item` with `name=OPT1_DHCP`, selected interface `opt1`, `ipprotocol=inet`, empty `monitor`, and `monitor_disable=1`.

## WRITE PATH

Endpoint: `/api/routing/settings/set_gateway/{uuid}`

Method: `POST`

Payload monad: `gateway_item`

Evidence: official routing API lists `POST routing/settings/set_gateway $uuid`; live `get_gateway` returns the writable `gateway_item` field structure.

## PAYLOAD SCHEMA

Relevant fields observed live:

- `name`
- `interface`
- `ipprotocol`
- `gateway`
- `monitor`
- `monitor_disable`
- `descr`
- `disabled`
- `priority`
- `weight`
- `fargw`
- `force_down`
- `monitor_noroute`
- `monitor_killstates`

The monitor IP field is `monitor`. Gateway monitoring disable flag is `monitor_disable`; enabling monitoring requires `monitor_disable=0`.

## DYNAMIC GATEWAY COMPATIBILITY

Live `WAN_DHCP` and `OPT1_DHCP` appear as DHCP/dynamic gateways because `gateway` is empty and they are interface-generated. Direct production edits are blocked until persistence is verified against DHCP renewal behavior.

Required questions answered:

1. Monitor IP is stored on the gateway object.
2. Field name is `monitor`.
3. Dynamic gateway update is not approved yet.
4. Dynamic behavior preservation is unverified.
5. Gateway identity could be affected if OPNsense regenerates dynamic entries after DHCP renewal.
6. Apply/reconfigure is required through `/api/routing/settings/reconfigure`.
7. Monitoring is re-enabled with `monitor_disable=0`.
8. DHCP renewal persistence is unverified.
9. Dynamic gateway recreation risk remains open.
10. Runtime name is stable for current live state; UUID persistence is not guaranteed for regenerated dynamic gateways.
11. UUID persistence must be verified before production writes.

## APPLY PATH

Endpoint: `/api/routing/settings/reconfigure`

Method: `POST`

Evidence: official routing API documents reconfigure.

## ROLLBACK PLAN

Preferred schema verification uses a temporary gateway object, not live production dynamic gateways. Rollback deletes the temporary UUID and reconfigures routing.

## Result

Production monitor-IP updates remain blocked. Controlled temporary gateway schema testing is possible only after explicit approval and safe temporary IP selection.
