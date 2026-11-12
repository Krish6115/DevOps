class GatewayResolutionError(RuntimeError):
    pass


def gateway_rows(gateway_payload):
    if not isinstance(gateway_payload, dict):
        return []
    if "rows" in gateway_payload:
        return gateway_payload.get("rows") or []
    if "data" in gateway_payload:
        return gateway_payload.get("data", {}).get("rows", []) or []
    if "gateways" in gateway_payload:
        return gateway_payload.get("gateways", {}).get("data", {}).get("rows", []) or []
    return []


def _bool_matches(value, desired):
    if desired is None:
        return True
    return bool(value) == bool(desired)


def resolve_gateway_identity(config, gateway_payload, business_identity):
    if business_identity not in config.gateway_identities:
        raise GatewayResolutionError("Unknown gateway business identity: " + business_identity)
    rule = config.gateway_identities[business_identity]
    candidates = []
    for row in gateway_rows(gateway_payload):
        if str(row.get("interface", "")).lower() != rule.interface.lower():
            continue
        if str(row.get("ipprotocol", "inet")).lower() != rule.ipprotocol.lower():
            continue
        if not _bool_matches(row.get("dynamic"), rule.dynamic):
            continue
        candidates.append(row)
    if len(candidates) == 1:
        row = candidates[0]
        return {
            "business_identity": business_identity,
            "logical_gateway": rule.logical_gateway,
            "configured_name": rule.configured_name,
            "expected_runtime_name": rule.expected_runtime_name,
            "runtime_name": row.get("name"),
            "uuid": row.get("uuid"),
            "interface": row.get("interface"),
            "if": row.get("if"),
            "ipprotocol": row.get("ipprotocol"),
            "gateway": row.get("gateway"),
            "dynamic": row.get("dynamic"),
            "status": row.get("status"),
            "row": row,
            "status_code": "FOUND",
        }
    if len(candidates) > 1:
        raise GatewayResolutionError("Ambiguous gateway identity " + business_identity + ": " + ", ".join(str(row.get("name")) for row in candidates))
    raise GatewayResolutionError("Gateway identity not found: " + business_identity + " interface=" + rule.interface + " protocol=" + rule.ipprotocol)


def resolve_all_gateway_identities(config, gateway_payload):
    resolved = {}
    errors = {}
    for business_identity in sorted(config.gateway_identities.keys()):
        try:
            resolved[business_identity] = resolve_gateway_identity(config, gateway_payload, business_identity)
        except GatewayResolutionError as exc:
            errors[business_identity] = str(exc)
    return {"resolved": resolved, "errors": errors}


def business_identities_for_gateway_order(config):
    identities = ["primary_wan_ipv4"]
    if len(config.wan.ids) > 1:
        identities.append("secondary_wan_airtel_ipv4")
    return identities
