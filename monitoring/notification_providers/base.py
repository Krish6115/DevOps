import json
import logging
import logging.handlers
import os
import time


STATUS_SUCCESS = "SUCCESS"
STATUS_FAILURE = "FAILURE"
STATUS_UNKNOWN = "UNKNOWN"


def _project_path(path):
    if os.path.isabs(path):
        return path
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    return os.path.join(project_root, path)


def _as_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "yes", "true", "on")


def _as_int(value, default):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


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


class NotificationProvider:
    provider_name = "base"
    config_section = None

    def __init__(self, config):
        self.config = config
        self.provider_config = config.event_config(self.config_section or "provider_" + self.provider_name)
        self.logger = self._build_logger()

    def enabled(self):
        return _as_bool(self.provider_config.get("enabled", "true"), True)

    def _build_logger(self):
        log_file = _project_path(self.provider_config.get("log_file", "monitoring/provider_{0}.log".format(self.provider_name)))
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        logger = logging.getLogger("monitoring.provider.{0}.{1}".format(self.provider_name, abs(hash(log_file))))
        logger.setLevel(logging.INFO)
        logger.propagate = False
        if not logger.handlers:
            handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=_as_int(self.provider_config.get("log_max_bytes"), self.config.log_max_bytes()),
                backupCount=_as_int(self.provider_config.get("log_backup_count"), self.config.log_backup_count()),
                encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
        return logger

    def log(self, record):
        try:
            self.logger.info(json.dumps(record, sort_keys=True))
        except Exception:
            pass

    def result(self, status, message, started, details=None):
        return {
            "provider": self.provider_name,
            "status": status,
            "message": message,
            "execution_time_ms": int((time.time() - started) * 1000),
            "details": details or {}
        }

    def send(self, title, message, severity, metadata):
        raise NotImplementedError("Providers must implement send(title, message, severity, metadata)")

