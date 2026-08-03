STATUS_RUNNING = "RUNNING"
STATUS_STOPPED = "STOPPED"
STATUS_UNKNOWN = "UNKNOWN"
STATUS_ERROR = "ERROR"


def normalize_service_status(status):
    text = str(status or "").strip().upper()
    if text in ("RUNNING", "UP", "ONLINE", "OK", "ACTIVE", "STARTED"):
        return STATUS_RUNNING
    if text in ("STOPPED", "DOWN", "OFFLINE", "FAILED", "INACTIVE", "DEAD"):
        return STATUS_STOPPED
    if text in ("ERROR", "EXCEPTION"):
        return STATUS_ERROR
    return STATUS_UNKNOWN


def get_service_status(service_name):
    """
    Service status detection abstraction.

    The real provider should be connected here later. Suitable production
    sources are pfSense service status pages, pfSense API output, a shell
    command executed on pfSense, or another existing project mechanism.

    This placeholder deliberately returns UNKNOWN instead of inventing service
    state. Provider failures should return ERROR with an error message.
    """
    return {
        "service_name": service_name,
        "status": STATUS_UNKNOWN,
        "error": None,
        "source": "not_configured"
    }

