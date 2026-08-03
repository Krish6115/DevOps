try:
    from monitoring.notification_providers.email_provider import EmailProvider
    from monitoring.notification_providers.ntfy_provider import NtfyProvider
    from monitoring.notification_providers.slack_provider import SlackProvider
    from monitoring.notification_providers.sms_provider import SmsProvider
    from monitoring.notification_providers.teams_provider import TeamsProvider
    from monitoring.notification_providers.webhook_provider import WebhookProvider
except ImportError:
    from email_provider import EmailProvider
    from ntfy_provider import NtfyProvider
    from slack_provider import SlackProvider
    from sms_provider import SmsProvider
    from teams_provider import TeamsProvider
    from webhook_provider import WebhookProvider


PROVIDERS = {
    "ntfy": NtfyProvider,
    "webhook": WebhookProvider,
    "email": EmailProvider,
    "sms": SmsProvider,
    "slack": SlackProvider,
    "teams": TeamsProvider
}


def get_notification_provider(provider_name, config):
    provider_class = PROVIDERS.get(str(provider_name or "").strip().lower())
    if provider_class is None:
        return None
    return provider_class(config)

