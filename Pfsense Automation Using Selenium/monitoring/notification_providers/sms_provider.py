import time

try:
    from monitoring.notification_providers.base import STATUS_UNKNOWN, NotificationProvider
except ImportError:
    from base import STATUS_UNKNOWN, NotificationProvider


class SmsProvider(NotificationProvider):
    provider_name = "sms"
    config_section = "provider_sms"

    def send(self, title, message, severity, metadata):
        started = time.time()
        result = self.result(
            STATUS_UNKNOWN,
            "sms provider placeholder; vendor API integration will be added later",
            started,
            {
                "provider": self.provider_config.get("provider", ""),
                "recipient": self.provider_config.get("recipient", "")
            }
        )
        self.log({"provider": self.provider_name, "action": "placeholder", "result": result})
        return result

