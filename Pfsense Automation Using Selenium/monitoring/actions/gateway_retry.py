import json
import logging
import logging.handlers
import os
import socket
import time
from datetime import datetime

try:
    from monitoring.actions.action_engine import execute_fastapi_request, parse_headers, parse_json_body
    from monitoring.config import load_config
    from monitoring.gateway_provider import STATUS_DOWN, STATUS_UP, get_gateway_status, normalize_gateway_status
    from monitoring.notification import send_notification
except ImportError:
    from action_engine import execute_fastapi_request, parse_headers, parse_json_body
    from config import load_config
    from gateway_provider import STATUS_DOWN, STATUS_UP, get_gateway_status, normalize_gateway_status
    from notification import send_notification


GATEWAY_PREFIX = "gateway_"
_LOGGER_CACHE = {}


def _timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _project_path(path):
    if os.path.isabs(path):
        return path
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    return os.path.join(project_root, path)


def _event_value(config, section, name, default=None):
    return config.event_config(section).get(name, default)


def _event_bool(config, section, name, default=False):
    value = _event_value(config, section, name, default)
    return str(value).strip().lower() in ("1", "yes", "true", "on")


def _event_int(config, section, name, default):
    try:
        return int(str(_event_value(config, section, name, default)).strip())
    except (TypeError, ValueError):
        return default


def _format_template(template, values):
    try:
        return str(template).format(**values)
    except Exception:
        return str(template)


def _log(config, section, record):
    try:
        log_file = _project_path(_event_value(config, section, "action_log_file", "monitoring/gateway_action.log"))
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        logger = _LOGGER_CACHE.get(log_file)
        if logger is None:
            logger = logging.getLogger("monitoring.gateway_action.{0}".format(abs(hash(log_file))))
            logger.setLevel(logging.INFO)
            logger.propagate = False
            handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=_event_int(config, section, "action_log_max_bytes", config.log_max_bytes()),
                backupCount=_event_int(config, section, "action_log_backup_count", config.log_backup_count()),
                encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
            _LOGGER_CACHE[log_file] = logger
        record["timestamp"] = record.get("timestamp", _timestamp())
        logger.info(json.dumps(record, sort_keys=True))
    except Exception:
        pass


def _configured_gateway_sections(config):
    sections = []
    for section in config.event_names():
        if section.startswith(GATEWAY_PREFIX):
            sections.append(section)
    return sections


def _gateway_name(config, section):
    return _event_value(config, section, "gateway_name", section[len(GATEWAY_PREFIX):])


def _notification_values(config, section, gateway_name, status):
    return {
        "gateway_name": gateway_name,
        "status": status,
        "hostname": socket.gethostname(),
        "timestamp": _timestamp(),
        "retry_count": config.event_retry_count(section),
        "retry_interval": config.event_retry_interval(section)
    }


def _send_final_gateway_notification(config, section, gateway_name, status):
    values = _notification_values(config, section, gateway_name, status)
    return send_notification(
        event_type=section,
        title=_format_template(_event_value(config, section, "alert_title", "Gateway Down"), values),
        message=_format_template(
            _event_value(
                config,
                section,
                "alert_message",
                "Hostname: {hostname} | Gateway: {gateway_name} | Status: {status} | Time: {timestamp}"
            ),
            values
        ),
        severity="critical",
        metadata=values
    )


def _fastapi_settings(config, section):
    return {
        "url": _event_value(config, section, "fastapi_url", ""),
        "method": _event_value(config, section, "fastapi_method", "POST"),
        "timeout": _event_int(config, section, "fastapi_timeout", 15),
        "headers": parse_headers(_event_value(config, section, "fastapi_headers", "")),
        "json_body": parse_json_body(_event_value(config, section, "fastapi_json_body", "{}")),
        "verify_ssl": config.verify_ssl()
    }


def handle_gateway_down(section, config_file=None, sleep_fn=time.sleep):
    config = load_config(config_file) if config_file else load_config()
    gateway_name = _gateway_name(config, section)
    retry_enabled = _event_bool(config, section, "retry_enabled", False)
    notify_after_retry = _event_bool(config, section, "notify_after_retry", True)
    retry_count = config.event_retry_count(section)
    retry_interval = config.event_retry_interval(section)
    fastapi = _fastapi_settings(config, section)
    summary = {
        "section": section,
        "gateway": gateway_name,
        "initial_status": STATUS_DOWN,
        "final_status": STATUS_DOWN,
        "actions": 0,
        "recovered": False,
        "notification_sent": False,
        "errors": 0,
        "results": []
    }

    if not config.event_enabled(section):
        _log(config, section, {
            "event": section,
            "gateway": gateway_name,
            "action": "skipped",
            "reason": "gateway action disabled"
        })
        return summary

    if not retry_enabled:
        _log(config, section, {
            "event": section,
            "gateway": gateway_name,
            "action": "retry_disabled",
            "notification_sent": False
        })
        return summary

    for attempt in range(1, retry_count + 1):
        action_result = execute_fastapi_request(**fastapi)
        summary["actions"] += 1
        if not action_result.get("success"):
            summary["errors"] += 1
        _log(config, section, {
            "event": section,
            "gateway": gateway_name,
            "attempt": attempt,
            "action": "fastapi_request",
            "result": action_result
        })
        summary["results"].append({
            "attempt": attempt,
            "action_result": action_result
        })

        if retry_interval > 0:
            sleep_fn(retry_interval)

        status_info = get_gateway_status(gateway_name)
        status = normalize_gateway_status(status_info.get("status"))
        summary["final_status"] = status
        _log(config, section, {
            "event": section,
            "gateway": gateway_name,
            "attempt": attempt,
            "action": "gateway_recheck",
            "status": status,
            "status_info": status_info
        })
        summary["results"][-1]["status_after_action"] = status_info

        if status == STATUS_UP:
            summary["recovered"] = True
            _log(config, section, {
                "event": section,
                "gateway": gateway_name,
                "action": "recovered",
                "attempt": attempt
            })
            return summary
        if status != STATUS_DOWN:
            summary["errors"] += 1
            return summary

    if notify_after_retry and summary["final_status"] == STATUS_DOWN:
        summary["notification_result"] = _send_final_gateway_notification(config, section, gateway_name, STATUS_DOWN)
        summary["notification_sent"] = True

    _log(config, section, {
        "event": section,
        "gateway": gateway_name,
        "action": "retry_exhausted",
        "final_status": summary["final_status"],
        "notification_sent": summary["notification_sent"]
    })
    return summary


def handle_all_down_gateways(down_gateways=None, config_file=None, sleep_fn=time.sleep):
    config = load_config(config_file) if config_file else load_config()
    if down_gateways is None:
        down_gateways = _configured_gateway_sections(config)
    summary = {
        "checked": 0,
        "actions": 0,
        "recoveries": 0,
        "notifications": 0,
        "errors": 0,
        "results": []
    }
    for section in down_gateways:
        result = handle_gateway_down(section, config_file, sleep_fn)
        summary["checked"] += 1
        summary["actions"] += result.get("actions", 0)
        summary["recoveries"] += 1 if result.get("recovered") else 0
        summary["notifications"] += 1 if result.get("notification_sent") else 0
        summary["errors"] += result.get("errors", 0)
        summary["results"].append(result)
    return summary


if __name__ == "__main__":
    print(json.dumps(handle_all_down_gateways(sleep_fn=lambda seconds: None), indent=2, sort_keys=True))
