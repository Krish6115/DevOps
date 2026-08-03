STATUS_UP = "UP"
STATUS_DOWN = "DOWN"
STATUS_UNKNOWN = "UNKNOWN"
STATUS_ERROR = "ERROR"


def normalize_interface_status(status):
    text = str(status or "").strip().upper()
    if text in ("UP", "ONLINE", "OK", "ACTIVE", "RUNNING", "AVAILABLE"):
        return STATUS_UP
    if text in ("DOWN", "OFFLINE", "FAILED", "INACTIVE", "NO CARRIER", "UNAVAILABLE"):
        return STATUS_DOWN
    if text in ("ERROR", "EXCEPTION"):
        return STATUS_ERROR
    return STATUS_UNKNOWN


def get_interface_status(interface_name):
    """
    Interface status detection abstraction.

    The real provider should be connected here later. Suitable production
    sources are pfSense interface status output, a pfSense API endpoint, a shell
    command executed on pfSense, or another existing project mechanism.

    This placeholder deliberately returns UNKNOWN instead of inventing interface
    state. Provider failures should return ERROR with an error message.
    """
    return {
        "interface_name": interface_name,
        "status": STATUS_UNKNOWN,
        "error": None,
        "source": "not_configured"
    }

