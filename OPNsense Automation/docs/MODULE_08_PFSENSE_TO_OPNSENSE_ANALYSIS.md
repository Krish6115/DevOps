# Module 08 - DNS Host Overrides: pfSense to OPNsense Analysis

## Legacy pfSense behavior
Module 08 reads workbook sheet `dns_overrides` and creates Unbound host overrides. Legacy reset behavior could delete and recreate entries.

## OPNsense equivalent
OPNsense uses Unbound host override API endpoints. The migration preserves the create/update intent but rejects destructive blind replacement.

## Preserved intent
- Workbook-driven DNS override creation
- Host/domain/IP record semantics
- Apply/reconfigure after future approved writes

## Safety improvements
- Identity is hostname plus domain
- Duplicate desired host/domain combinations are blocked
- Existing identity with different IP is blocked as a collision
- Unrelated overrides are never deleted

## Final classification
DRY_RUN_READY.
