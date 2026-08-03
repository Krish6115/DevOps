import json
import ssl
import time
import urllib.error
import urllib.request

try:
    from monitoring.notification_providers.base import STATUS_FAILURE, STATUS_SUCCESS, NotificationProvider, _as_bool, _as_int, parse_headers
except ImportError:
    from base import STATUS_FAILURE, STATUS_SUCCESS, NotificationProvider, _as_bool, _as_int, parse_headers


class WebhookProvider(NotificationProvider):
    provider_name = "webhook"
    config_section = "provider_webhook"

    def send(self, title, message, severity, metadata):
        started = time.time()
        if not self.enabled():
            result = self.result("UNKNOWN", "webhook provider disabled", started)
            self.log({"provider": self.provider_name, "action": "skipped", "result": result})
            return result

        url = self.provider_config.get("url", "")
        method = self.provider_config.get("method", "POST").upper()
        timeout = _as_int(self.provider_config.get("timeout"), 15)
        verify_ssl = _as_bool(self.provider_config.get("verify_ssl", "true"), True)
        headers = parse_headers(self.provider_config.get("headers", ""))
        payload = {
            "title": title,
            "message": message,
            "severity": severity,
            "metadata": metadata or {}
        }

        if not url:
            result = self.result(STATUS_FAILURE, "webhook url is empty", started)
            self.log({"provider": self.provider_name, "destination": url, "result": result})
            return result
        if method not in ("GET", "POST"):
            result = self.result(STATUS_FAILURE, "unsupported webhook method: {0}".format(method), started)
            self.log({"provider": self.provider_name, "destination": url, "result": result})
            return result

        data = None
        if method == "POST":
            data = json.dumps(payload).encode("utf-8")
            headers.setdefault("Content-Type", "application/json")

        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        context = None if verify_ssl else ssl._create_unverified_context()

        try:
            with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
                body = response.read().decode("utf-8", "replace")
                status_code = getattr(response, "status", response.getcode())
                status = STATUS_SUCCESS if 200 <= int(status_code) < 300 else STATUS_FAILURE
                result = self.result(status, "webhook request completed", started, {
                    "http_status": status_code,
                    "response": body
                })
        except urllib.error.HTTPError as exc:
            result = self.result(STATUS_FAILURE, str(exc), started, {
                "http_status": exc.code,
                "response": exc.read().decode("utf-8", "replace")
            })
        except Exception as exc:
            result = self.result(STATUS_FAILURE, repr(exc), started)

        self.log({
            "provider": self.provider_name,
            "destination": url,
            "method": method,
            "result": result
        })
        return result

