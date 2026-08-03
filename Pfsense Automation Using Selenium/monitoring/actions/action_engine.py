import json
import ssl
import urllib.error
import urllib.request


def parse_headers(value):
    headers = {}
    if not value:
        return headers
    text = str(value).strip()
    try:
        decoded = json.loads(text)
        if isinstance(decoded, dict):
            for name, header_value in decoded.items():
                headers[str(name)] = str(header_value)
            return headers
    except ValueError:
        pass
    for item in text.split(";"):
        if ":" in item:
            name, header_value = item.split(":", 1)
            headers[name.strip()] = header_value.strip()
    return headers


def parse_json_body(value):
    if not value:
        return None
    try:
        return json.loads(str(value))
    except ValueError:
        return {"raw": str(value)}


def execute_fastapi_request(url, method="POST", headers=None, json_body=None, timeout=15, verify_ssl=True):
    method = str(method or "POST").upper()
    if method not in ("GET", "POST"):
        return {
            "success": False,
            "status": "invalid_method",
            "error": "unsupported method: {0}".format(method),
            "response": ""
        }
    if not url:
        return {
            "success": False,
            "status": "config_error",
            "error": "fastapi_url is empty",
            "response": ""
        }

    request_headers = dict(headers or {})
    data = None
    if method == "POST":
        data = json.dumps(json_body or {}).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/json")

    request = urllib.request.Request(url, data=data, headers=request_headers, method=method)
    context = None if verify_ssl else ssl._create_unverified_context()

    try:
        with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
            body = response.read().decode("utf-8", "replace")
            status_code = getattr(response, "status", response.getcode())
            return {
                "success": 200 <= int(status_code) < 300,
                "status": status_code,
                "error": None,
                "response": body
            }
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        return {
            "success": False,
            "status": exc.code,
            "error": str(exc),
            "response": body
        }
    except Exception as exc:
        return {
            "success": False,
            "status": "exception",
            "error": repr(exc),
            "response": ""
        }

