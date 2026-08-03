import configparser
import json
import os
import re
import threading


DEFAULT_CONFIG_FILE = os.path.join(os.path.dirname(__file__), "notification.ini")
CONFIG_SECTIONS = ("notification", "notification_headers")
SECTION_OPTION_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_CONFIG_CACHE = {}
_CONFIG_LOCK = threading.RLock()


def _as_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "yes", "true", "on")


def _as_int(value, default):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def _as_duration_seconds(value, default):
    if value is None:
        return default
    text = str(value).strip().lower()
    match = re.match(r"^(\d+)\s*([smhd]?)$", text)
    if not match:
        return default
    amount = int(match.group(1))
    unit = match.group(2)
    multipliers = {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}
    return amount * multipliers.get(unit, 1)


class NotificationConfig:
    def __init__(self, config_file=DEFAULT_CONFIG_FILE):
        self.config_file = config_file
        self.parser = configparser.RawConfigParser()
        self.parser.optionxform = str
        self.loaded_files = self.parser.read(config_file)

    def loaded(self):
        return len(self.loaded_files) > 0

    def is_enabled(self):
        return _as_bool(self.get_notification_value("enabled", "true"), True)

    def url(self):
        return self.get_notification_value("url", "")

    def timeout(self):
        return _as_int(self.get_notification_value("timeout", "15"), 15)

    def retry_count(self):
        return _as_int(self.get_notification_value("retry_count", "0"), 0)

    def retry_delay(self):
        return _as_duration_seconds(self.get_notification_value("retry_delay", "5"), 5)

    def verify_ssl(self):
        return _as_bool(self.get_notification_value("verify_ssl", "true"), True)

    def default_severity(self):
        return self.get_notification_value("default_severity", "info")

    def log_level(self):
        return self.get_notification_value("log_level", "INFO").upper()

    def schema_version(self):
        return _as_int(self.get_notification_value("schema_version", "1"), 1)

    def message_format(self):
        return self.get_notification_value("message_format", "plain")

    def max_message_length(self):
        return _as_int(self.get_notification_value("max_message_length", "4000"), 4000)

    def log_max_bytes(self):
        return _as_int(self.get_notification_value("log_max_bytes", "1048576"), 1048576)

    def log_backup_count(self):
        return _as_int(self.get_notification_value("log_backup_count", "5"), 5)

    def redact_headers(self):
        raw_value = self.get_notification_value("redact_headers", "Authorization,X-Api-Key,X-Auth-Token")
        return set([item.strip().lower() for item in str(raw_value).split(",") if item.strip()])

    def log_file(self):
        log_file = self.get_notification_value("log_file", "monitoring/notification.log")
        if os.path.isabs(log_file):
            return log_file
        project_root = os.path.dirname(os.path.dirname(__file__))
        return os.path.join(project_root, log_file)

    def headers(self):
        headers = {}
        inline_headers = self.get_notification_value("headers", "")
        if inline_headers:
            try:
                decoded = json.loads(inline_headers)
                if isinstance(decoded, dict):
                    headers.update(decoded)
            except ValueError:
                for item in inline_headers.split(";"):
                    if ":" in item:
                        name, value = item.split(":", 1)
                        headers[name.strip()] = value.strip()
        if not self.parser.has_section("notification_headers"):
            return self._sanitize_headers(headers)
        headers.update(dict(self.parser.items("notification_headers")))
        return self._sanitize_headers(headers)

    def event_names(self):
        return [
            section for section in self.parser.sections()
            if section not in CONFIG_SECTIONS
        ]

    def event_config(self, event_type):
        if not self.parser.has_section(event_type):
            return {}
        return dict(self.parser.items(event_type))

    def event_enabled(self, event_type):
        event_config = self.event_config(event_type)
        return _as_bool(event_config.get("enabled", "true"), True)

    def event_immediate(self, event_type):
        event_config = self.event_config(event_type)
        return _as_bool(event_config.get("immediate", "false"), False)

    def event_crons(self, event_type):
        event_config = self.event_config(event_type)
        crons = []
        for key in sorted(event_config.keys()):
            if key.lower() == "cron" or key.lower().startswith("cron"):
                value = event_config[key].strip()
                if value:
                    crons.append(value)
        return crons

    def event_retry_count(self, event_type):
        event_config = self.event_config(event_type)
        return _as_int(event_config.get("retry_count", self.retry_count()), self.retry_count())

    def event_retry_delay(self, event_type):
        event_config = self.event_config(event_type)
        return _as_duration_seconds(
            event_config.get("retry_delay", event_config.get("retry_interval", self.retry_delay())),
            self.retry_delay()
        )

    def event_retry_interval(self, event_type):
        event_config = self.event_config(event_type)
        return _as_duration_seconds(event_config.get("retry_interval"), self.event_retry_delay(event_type))

    def event_cooldown(self, event_type):
        event_config = self.event_config(event_type)
        return _as_duration_seconds(event_config.get("cooldown"), 0)

    def event_threshold(self, event_type, default=None):
        event_config = self.event_config(event_type)
        value = event_config.get("threshold", default)
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def get_notification_value(self, name, default=None):
        if self.parser.has_section("notification"):
            return self.parser.get("notification", name, fallback=default)
        return self.parser.defaults().get(name, default)

    def _sanitize_headers(self, headers):
        clean_headers = {}
        for name, value in headers.items():
            name = str(name).strip()
            value = str(value).strip()
            if not name or not SECTION_OPTION_RE.match(name):
                continue
            if "\r" in value or "\n" in value:
                continue
            clean_headers[name] = value
        return clean_headers


def load_config(config_file=DEFAULT_CONFIG_FILE):
    config_path = os.path.abspath(config_file)
    with _CONFIG_LOCK:
        if config_path not in _CONFIG_CACHE:
            _CONFIG_CACHE[config_path] = NotificationConfig(config_path)
        return _CONFIG_CACHE[config_path]


def reload_config(config_file=DEFAULT_CONFIG_FILE):
    config_path = os.path.abspath(config_file)
    with _CONFIG_LOCK:
        _CONFIG_CACHE[config_path] = NotificationConfig(config_path)
        return _CONFIG_CACHE[config_path]
