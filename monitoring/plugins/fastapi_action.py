import json
import logging
import logging.handlers
import os
import time

try:
    from monitoring.actions.action_engine import execute_fastapi_request, parse_headers, parse_json_body
    from monitoring.config import load_config
except ImportError:
    from actions.action_engine import execute_fastapi_request, parse_headers, parse_json_body
    from config import load_config


PLUGIN_NAME = "fastapi_action"
SUPPORTED_EVENTS = (
    "gateway_down",
    "gateway_up",
    "service_down",
    "service_up",
    "interface_down",
    "temperature_critical"
)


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
    log_file = _project_path(plugin_config.get("log_file", "monitoring/plugin_fastapi.log"))
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    logger = logging.getLogger("monitoring.plugin.fastapi_action.{0}".format(abs(hash(log_file))))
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


def execute(context):
    started = time.time()
    config = load_config()
    plugin_config = config.event_config("plugin_fastapi")
    logger = _logger(config, plugin_config)

    if not _as_bool(plugin_config.get("enabled", "true"), True):
        result = {
            "plugin": PLUGIN_NAME,
            "status": "UNKNOWN",
            "message": "plugin disabled",
            "execution_time_ms": 0
        }
        _log(logger, {"event": context.event_type, "action": "skipped", "result": result})
        return result

    body = parse_json_body(plugin_config.get("json_body", "{}")) or {}
    if isinstance(body, dict):
        body.setdefault("event_context", context.to_dict())

    action_result = execute_fastapi_request(
        url=plugin_config.get("url", ""),
        method=plugin_config.get("method", "POST"),
        headers=parse_headers(plugin_config.get("headers", "")),
        json_body=body,
        timeout=_as_int(plugin_config.get("timeout"), 15),
        verify_ssl=_as_bool(plugin_config.get("verify_ssl", config.verify_ssl()), config.verify_ssl())
    )
    status = "SUCCESS" if action_result.get("success") else "FAILURE"
    result = {
        "plugin": PLUGIN_NAME,
        "status": status,
        "message": action_result.get("error") or "FastAPI action executed",
        "execution_time_ms": int((time.time() - started) * 1000),
        "details": action_result
    }
    _log(logger, {
        "event": context.event_type,
        "action": "fastapi_action",
        "request": {
            "url": plugin_config.get("url", ""),
            "method": plugin_config.get("method", "POST"),
            "timeout": plugin_config.get("timeout", "15")
        },
        "response": action_result,
        "result": result
    })
    return result

