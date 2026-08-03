import time

try:
    from monitoring.notification_providers.base import STATUS_UNKNOWN, NotificationProvider
except ImportError:
    from base import STATUS_UNKNOWN, NotificationProvider


class SlackProvider(NotificationProvider):
    provider_name = "slack"
    config_section = "provider_slack"

    def send(self, title, message, severity, metadata):
        started = time.time()
        result = self.result(
            STATUS_UNKNOWN,
            "slack provider placeholder; Slack webhook formatting will be added later",
            started,
            {"webhook_url_configured": bool(self.provider_config.get("webhook_url", ""))}
        )
        self.log({"provider": self.provider_name, "action": "placeholder", "result": result})
        return result

