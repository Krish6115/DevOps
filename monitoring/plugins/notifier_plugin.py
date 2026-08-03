import json
import logging
import logging.handlers
import os
import time

try:
    from monitoring.config import load_config
    from monitoring.notification_providers.factory import get_notification_provider
except ImportError:
    from config import load_config
    from notification_providers.factory import get_notification_provider


PLUGIN_NAME = "notifier_plugin"
SUPPORTED_EVENTS = ("*",)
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


def _logger(config, plugin_config):
    log_file = _project_path(plugin_config.get("log_file", "monitoring/plugin_notifier.log"))
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    logger = logging.getLogger("monitoring.plugin.notifier.{0}".format(abs(hash(log_file))))
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=_as_int(plugin_config.get("log_max_bytes"), config.log_max_bytes()),
            backupCount=_as_int(plugin_config.get("log_backup_count"), config.log_backup_count()),
            encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    return logger


def _log(logger, record):
    try:
        logger.info(json.dumps(record, sort_keys=True))
    except Exception:
        pass


def _format_template(template, context):
    values = context.to_dict()
    values.update(context.metadata or {})
    try:
        return str(template).format(**values)
    except Exception:
        return str(template)


def send_notification(context, plugin_config):
    provider = str(plugin_config.get("provider", "ntfy")).strip().lower()
    config = load_config()
    notification_provider = get_notification_provider(provider, config)
    if notification_provider is None:
        return {
            "status": STATUS_FAILURE,
            "message": "unsupported notification provider: {0}".format(provider),
            "details": {}
        }
    return notification_provider.send(
        title=_format_template(plugin_config.get("title", "Monitoring Event"), context),
        message=_format_template(plugin_config.get("message", "Event {event_type} from {hostname} with severity {severity}"), context),
        severity=context.severity,
        metadata=context.to_dict()
    )


def execute(context):
    started = time.time()
    config = load_config()
    plugin_config = config.event_config("plugin_notifier")
    logger = _logger(config, plugin_config)

    if not _as_bool(plugin_config.get("enabled", "true"), True):
        result = {
            "plugin": PLUGIN_NAME,
            "status": STATUS_UNKNOWN,
            "message": "plugin disabled",
            "execution_time_ms": 0
        }
        _log(logger, {"event": context.event_type, "action": "skipped", "result": result})
        return result

    action_result = send_notification(context, plugin_config)
    result = {
        "plugin": PLUGIN_NAME,
        "status": action_result.get("status", STATUS_UNKNOWN),
        "message": action_result.get("message", ""),
        "execution_time_ms": int((time.time() - started) * 1000),
        "details": action_result.get("details", {})
    }
    _log(logger, {
        "event": context.event_type,
        "action": "notifier",
        "provider": plugin_config.get("provider", "ntfy"),
        "result": result
    })
    return result
