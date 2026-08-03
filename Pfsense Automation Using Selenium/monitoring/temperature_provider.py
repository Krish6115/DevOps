STATUS_OK = "OK"
STATUS_UNKNOWN = "UNKNOWN"
STATUS_ERROR = "ERROR"


def normalize_temperature(value):
    if value is None:
        return {
            "status": STATUS_UNKNOWN,
            "temperature": None,
            "error": None
        }
    if isinstance(value, dict):
        status = str(value.get("status", "")).strip().upper()
        if status == STATUS_ERROR:
            return {
                "status": STATUS_ERROR,
                "temperature": None,
                "error": value.get("error") or "temperature provider returned ERROR"
            }
        raw_temperature = value.get("temperature", value.get("value"))
    else:
        raw_temperature = value
    try:
        return {
            "status": STATUS_OK,
            "temperature": float(raw_temperature),
            "error": None
        }
    except (TypeError, ValueError):
        text = str(raw_temperature or "").strip().upper()
        if text in ("UNKNOWN", ""):
            return {
                "status": STATUS_UNKNOWN,
                "temperature": None,
                "error": None
            }
        if text in ("ERROR", "EXCEPTION"):
            return {
                "status": STATUS_ERROR,
                "temperature": None,
                "error": "temperature provider returned ERROR"
            }
        return {
            "status": STATUS_UNKNOWN,
            "temperature": None,
            "error": None
        }


def get_temperature(sensor_name):
    """
    Temperature detection abstraction.

    The real provider should be connected here later. Suitable production
    sources are pfSense sensors, lm-sensors output, sysctl output, a pfSense API
    endpoint, or another existing project mechanism.

    This placeholder deliberately returns UNKNOWN instead of inventing sensor
    readings. Provider failures should return ERROR with an error message.
    """
    return {
        "sensor_name": sensor_name,
        "status": STATUS_UNKNOWN,
        "temperature": None,
        "error": None,
        "source": "not_configured"
    }

