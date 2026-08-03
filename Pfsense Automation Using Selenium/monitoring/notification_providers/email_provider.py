import time

try:
    from monitoring.notification_providers.base import STATUS_UNKNOWN, NotificationProvider
except ImportError:
    from base import STATUS_UNKNOWN, NotificationProvider


class EmailProvider(NotificationProvider):
    provider_name = "email"
    config_section = "provider_email"

    def send(self, title, message, severity, metadata):
        started = time.time()
        result = self.result(
            STATUS_UNKNOWN,
            "email provider placeholder; SMTP integration will be added later",
            started,
            {
                "smtp_server": self.provider_config.get("smtp_server", ""),
                "to": self.provider_config.get("to", "")
            }
        )
        self.log({"provider": self.provider_name, "action": "placeholder", "result": result})
        return result

