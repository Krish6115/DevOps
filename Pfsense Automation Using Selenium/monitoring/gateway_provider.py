STATUS_UP = "UP"
STATUS_DOWN = "DOWN"
STATUS_UNKNOWN = "UNKNOWN"
STATUS_ERROR = "ERROR"


def normalize_gateway_status(status):
    text = str(status or "").strip().upper()
    if text in ("UP", "ONLINE", "OK", "ACTIVE", "AVAILABLE"):
        return STATUS_UP
    if text in ("DOWN", "OFFLINE", "FAIL", "FAILED", "LOSS", "UNAVAILABLE"):
        return STATUS_DOWN
    if text in ("ERROR", "EXCEPTION"):
        return STATUS_ERROR
    return STATUS_UNKNOWN


def get_gateway_status(gateway_name):
    """
    Gateway status detection abstraction.

    The real provider should be connected here later. Suitable production
    sources are pfSense gateway status output, a pfSense API endpoint, a command
    executed on pfSense, or an existing project mechanism.

    This placeholder deliberately returns UNKNOWN instead of inventing status.
    Provider failures should return ERROR with an error message.
    """
    return {
        "gateway_name": gateway_name,
        "status": STATUS_UNKNOWN,
        "error": None,
        "source": "not_configured"
    }
