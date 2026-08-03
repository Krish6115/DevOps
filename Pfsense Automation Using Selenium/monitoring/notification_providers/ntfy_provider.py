try:
    from monitoring.notification_providers.webhook_provider import WebhookProvider
except ImportError:
    from webhook_provider import WebhookProvider


class NtfyProvider(WebhookProvider):
    provider_name = "ntfy"
    config_section = "provider_ntfy"

    def send(self, title, message, severity, metadata):
        server = self.provider_config.get("server", "https://ntfy.sh").rstrip("/")
        topic = self.provider_config.get("topic", "")
        token = self.provider_config.get("token", "")
        if not topic:
            plugin_metadata = metadata or {}
            destination_url = plugin_metadata.get("destination_url")
            if destination_url:
                self.provider_config["url"] = destination_url
            else:
                self.provider_config["url"] = ""
        else:
            self.provider_config["url"] = "{0}/{1}".format(server, topic)
        self.provider_config["method"] = "POST"
        if token:
            self.provider_config["headers"] = "Authorization: Bearer {0}".format(token)
        return super().send(title, message, severity, metadata)

