PFSENSE = "PFSENSE"
LINUX = "LINUX"
WINDOWS = "WINDOWS"
UNKNOWN = "UNKNOWN"


def normalize_platform(value):
    text = str(value or "").strip().upper()
    if "PFSENSE" in text or "FREEBSD" in text:
        return PFSENSE
    if "WINDOWS" in text or text.startswith("WIN"):
        return WINDOWS
    if "LINUX" in text:
        return LINUX
    return UNKNOWN


def detect_platform(connection=None):
    """
    Platform detection abstraction.

    A future remote transport can pass a connection object with run(command).
    The detector only identifies platform; deployment decisions remain in
    deploy.py/installer.py.
    """
    if connection is None:
        return {
            "platform": UNKNOWN,
            "raw": "",
            "error": "remote connection is not configured"
        }
    try:
        probes = (
            "cat /etc/version 2>/dev/null || true",
            "uname -a 2>/dev/null || ver"
        )
        raw_output = []
        for command in probes:
            result = connection.run(command)
            raw_output.append(str(result))
        raw = "\n".join(raw_output)
        return {
            "platform": normalize_platform(raw),
            "raw": raw,
            "error": None
        }
    except Exception as exc:
        return {
            "platform": UNKNOWN,
            "raw": "",
            "error": repr(exc)
        }

