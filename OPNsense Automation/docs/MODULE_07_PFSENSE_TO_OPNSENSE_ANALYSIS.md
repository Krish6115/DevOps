# Module 07 - DNS Resolver: pfSense to OPNsense Analysis

## Legacy pfSense behavior
Module 07 opens `/services_unbound.php`, configures resolver interface behavior, enables DHCP/static DHCP registration, then saves/applies.

## OPNsense equivalent
OPNsense exposes the same business intent through Unbound API settings. The implementation uses current live schema from `/api/unbound/settings/get` and builds a selective desired-state payload.

## Preserved intent
- DNS Resolver/Unbound configuration
- LAN-facing resolver behavior
- WAN-family outgoing behavior
- DHCP registration intent
- static DHCP registration intent

## Changed implementation approach
Selenium WebGUI locators are replaced by API-first dry-run planning. This is safer and more stable for OPNsense because the live API exposes the relevant model directly.

## Known schema difference
The legacy pfSense forwarding checkbox is not present as `general.forwarding` in the live OPNsense Unbound schema. The module preserves the field only if the live schema exposes it.

## Final classification
DRY_RUN_READY.
