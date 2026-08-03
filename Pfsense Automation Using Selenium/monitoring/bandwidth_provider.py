STATUS_OK = "OK"
STATUS_UNKNOWN = "UNKNOWN"
STATUS_ERROR = "ERROR"


def _as_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_clients(clients):
    normalized = []
    if not isinstance(clients, list):
        return normalized
    for client in clients:
        if not isinstance(client, dict):
            continue
        download = _as_float(client.get("download_mbps")) or 0.0
        upload = _as_float(client.get("upload_mbps")) or 0.0
        total = _as_float(client.get("total_mbps"))
        if total is None:
            total = download + upload
        normalized.append({
            "ip": client.get("ip", ""),
            "hostname": client.get("hostname", ""),
            "download_mbps": round(download, 2),
            "upload_mbps": round(upload, 2),
            "total_mbps": round(total, 2)
        })
    return sorted(normalized, key=lambda item: item["total_mbps"], reverse=True)


def normalize_bandwidth_statistics(data):
    if data is None:
        return {
            "status": STATUS_UNKNOWN,
            "bandwidth_mbps": None,
            "download_mbps": None,
            "upload_mbps": None,
            "top_clients": [],
            "error": None
        }
    if isinstance(data, dict):
        status = str(data.get("status", "")).strip().upper()
        if status == STATUS_ERROR:
            return {
                "status": STATUS_ERROR,
                "bandwidth_mbps": None,
                "download_mbps": None,
                "upload_mbps": None,
                "top_clients": _normalize_clients(data.get("top_clients")),
                "error": data.get("error") or "bandwidth provider returned ERROR"
            }
        if status == STATUS_UNKNOWN:
            return {
                "status": STATUS_UNKNOWN,
                "bandwidth_mbps": None,
                "download_mbps": None,
                "upload_mbps": None,
                "top_clients": _normalize_clients(data.get("top_clients")),
                "error": None
            }
        download = _as_float(data.get("download_mbps")) or 0.0
        upload = _as_float(data.get("upload_mbps")) or 0.0
        bandwidth = _as_float(data.get("bandwidth_mbps", data.get("total_mbps")))
        if bandwidth is None:
            bandwidth = download + upload
        return {
            "status": STATUS_OK,
            "bandwidth_mbps": round(bandwidth, 2),
            "download_mbps": round(download, 2),
            "upload_mbps": round(upload, 2),
            "top_clients": _normalize_clients(data.get("top_clients")),
            "error": None
        }
    bandwidth = _as_float(data)
    if bandwidth is None:
        text = str(data or "").strip().upper()
        if text in ("ERROR", "EXCEPTION"):
            return {
                "status": STATUS_ERROR,
                "bandwidth_mbps": None,
                "download_mbps": None,
                "upload_mbps": None,
                "top_clients": [],
                "error": "bandwidth provider returned ERROR"
            }
        return {
            "status": STATUS_UNKNOWN,
            "bandwidth_mbps": None,
            "download_mbps": None,
            "upload_mbps": None,
            "top_clients": [],
            "error": None
        }
    return {
        "status": STATUS_OK,
        "bandwidth_mbps": round(bandwidth, 2),
        "download_mbps": None,
        "upload_mbps": None,
        "top_clients": [],
        "error": None
    }


def get_bandwidth_statistics(interface_name):
    """
    Bandwidth statistics collection abstraction.

    The real provider should be connected here later. Suitable production
    sources are pfSense RRD/Monitoring, vnStat, ifconfig/netstat output,
    pfSense API output, or another existing project mechanism.

    This placeholder deliberately returns UNKNOWN instead of inventing bandwidth
    data. Provider failures should return ERROR with an error message.
    """
    return {
        "interface_name": interface_name,
        "status": STATUS_UNKNOWN,
        "bandwidth_mbps": None,
        "download_mbps": None,
        "upload_mbps": None,
        "top_clients": [],
        "error": None,
        "source": "not_configured"
    }

