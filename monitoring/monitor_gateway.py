import json
import logging
import logging.handlers
import os
import socket
from datetime import datetime

try:
    from monitoring.config import load_config
    from monitoring.gateway_provider import STATUS_DOWN, STATUS_ERROR, STATUS_UNKNOWN, STATUS_UP, get_gateway_status, normalize_gateway_status
    from monitoring.notification import send_notification
    from monitoring.scheduler import get_event_schedules
except ImportError:
    from config import load_config
    from gateway_provider import STATUS_DOWN, STATUS_ERROR, STATUS_UNKNOWN, STATUS_UP, get_gateway_status, normalize_gateway_status
    from notification import send_notification
    from scheduler import get_event_schedules


GATEWAY_PREFIX = "gateway_"
_LOGGER_CACHE = {}


def _timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _project_path(path):
    if os.path.isabs(path):
        return path
    project_root = os.path.dirname(os.path.dirname(__file__))
    return os.path.join(project_root, path)


def _event_value(config, section, name, default=None):
    return config.event_config(section).get(name, default)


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


def _load_state(state_file):
    try:
        with open(state_file, "r", encoding="utf-8") as fp:
            return json.load(fp)
    except Exception:
        return {}


def _save_state(state_file, state):
    try:
        state_dir = os.path.dirname(state_file)
        if state_dir and not os.path.exists(state_dir):
            os.makedirs(state_dir)
        with open(state_file, "w", encoding="utf-8") as fp:
            json.dump(state, fp, indent=2, sort_keys=True)
    except Exception:
        pass


def _log(config, section, record):
    try:
        log_file = _project_path(_event_value(config, section, "monitor_log_file", "monitoring/gateway_monitor.log"))
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        logger = _LOGGER_CACHE.get(log_file)
        if logger is None:
            logger = logging.getLogger("monitoring.gateway.{0}".format(abs(hash(log_file))))
            logger.setLevel(logging.INFO)
            logger.propagate = False
            handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=_event_int(config, section, "monitor_log_max_bytes", config.log_max_bytes()),
                backupCount=_event_int(config, section, "monitor_log_backup_count", config.log_backup_count()),
                encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
            _LOGGER_CACHE[log_file] = logger
        record["timestamp"] = record.get("timestamp", _timestamp())
        logger.info(json.dumps(record, sort_keys=True))
    except Exception:
        pass


def get_configured_gateways(config):
    gateways = []
    for section in config.event_names():
        if not section.startswith(GATEWAY_PREFIX):
            continue
        gateway_name = _event_value(config, section, "gateway_name", section[len(GATEWAY_PREFIX):])
        gateways.append({
            "section": section,
            "gateway_name": gateway_name,
            "enabled": config.event_enabled(section)
        })
    return gateways


def alert_id_for_gateway(gateway_name):
    text = str(gateway_name).strip().replace(" ", "_").replace("/", "_").replace("\\", "_")
    if not text:
        text = "unknown"
    return "gateway_{0}".format(text)


def _should_send_alert(gateway_state, now_epoch, cooldown):
    last_alert = float(gateway_state.get("last_alert_epoch", 0))
    return last_alert <= 0 or cooldown <= 0 or (now_epoch - last_alert) >= cooldown


def _notification_values(config, section, gateway_name, status_info, alert_id, hostname):
    return {
        "alert_id": alert_id,
        "gateway_name": gateway_name,
        "status": status_info.get("status", STATUS_UNKNOWN),
        "hostname": hostname,
        "timestamp": _timestamp(),
        "cooldown": config.event_cooldown(section),
        "details": status_info
    }


def _send_gateway_alert(config, section, gateway_name, status_info, alert_id, hostname):
    values = _notification_values(config, section, gateway_name, status_info, alert_id, hostname)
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


def _send_gateway_recovery(config, section, gateway_name, status_info, alert_id, hostname):
    values = _notification_values(config, section, gateway_name, status_info, alert_id, hostname)
    return send_notification(
        event_type=section,
        title=_format_template(_event_value(config, section, "recovery_title", "Gateway Recovered"), values),
        message=_format_template(
            _event_value(
                config,
                section,
                "recovery_message",
                "Hostname: {hostname} | Gateway: {gateway_name} | Status: {status} | Time: {timestamp}"
            ),
            values
        ),
        severity="info",
        metadata=values
    )


def check_gateways(config_file=None):
    config = load_config(config_file) if config_file else load_config()
    hostname = socket.gethostname()
    now_epoch = datetime.now().timestamp()
    summary = {
        "checked": 0,
        "alerts": 0,
        "recoveries": 0,
        "suppressed": 0,
        "errors": 0,
        "results": []
    }

    for gateway in get_configured_gateways(config):
        section = gateway["section"]
        gateway_name = gateway["gateway_name"]
        alert_id = alert_id_for_gateway(gateway_name)
        state_file = _project_path(_event_value(config, section, "state_file", "monitoring/state/gateway_state.json"))
        state = _load_state(state_file)
        gateway_state = state.get(gateway_name, {})
        if not gateway_state and alert_id in state:
            gateway_state = state.get(alert_id, {})
        if alert_id in state and alert_id != gateway_name:
            state.pop(alert_id, None)
        notification_result = None
        alert_generated = False
        alert_suppressed = False
        recovery_generated = False

        if not gateway["enabled"]:
            _log(config, section, {
                "event": section,
                "alert_id": alert_id,
                "gateway": gateway_name,
                "enabled": False,
                "alert_generated": False,
                "alert_suppressed": True,
                "recovery_generated": False,
                "reason": "gateway monitor disabled"
            })
            summary["suppressed"] += 1
            continue

        summary["checked"] += 1
        status_info = get_gateway_status(gateway_name)
        status = normalize_gateway_status(status_info.get("status"))
        was_alerting = bool(gateway_state.get("alerting", False))

        if status == STATUS_DOWN:
            if config.event_immediate(section) and _should_send_alert(gateway_state, now_epoch, config.event_cooldown(section)):
                notification_result = _send_gateway_alert(config, section, gateway_name, status_info, alert_id, hostname)
                alert_generated = True
                summary["alerts"] += 1
                gateway_state["last_alert_epoch"] = now_epoch
                gateway_state["last_alert_timestamp"] = _timestamp()
            else:
                alert_suppressed = True
                summary["suppressed"] += 1
            gateway_state["alerting"] = True
        elif status == STATUS_UP:
            if was_alerting:
                if config.event_immediate(section):
                    notification_result = _send_gateway_recovery(config, section, gateway_name, status_info, alert_id, hostname)
                    recovery_generated = True
                    summary["recoveries"] += 1
                gateway_state["alerting"] = False
                gateway_state["last_recovery_epoch"] = now_epoch
                gateway_state["last_recovery_timestamp"] = _timestamp()
        elif status == STATUS_ERROR:
            summary["errors"] += 1
        else:
            pass

        gateway_state["gateway_name"] = gateway_name
        gateway_state["last_status"] = status
        state[gateway_name] = gateway_state
        _save_state(state_file, state)

        _log(config, section, {
            "event": section,
            "alert_id": alert_id,
            "gateway": gateway_name,
            "status": status,
            "alert_generated": alert_generated,
            "alert_suppressed": alert_suppressed,
            "recovery_generated": recovery_generated,
            "error": status_info.get("error"),
            "notification_result": notification_result
        })
        summary["results"].append({
            "section": section,
            "gateway": gateway_name,
            "alert_id": alert_id,
            "status": status,
            "alert_generated": alert_generated,
            "alert_suppressed": alert_suppressed,
            "recovery_generated": recovery_generated,
            "error": status_info.get("error"),
            "notification_result": notification_result
        })

    return summary


def get_schedules(config_file=None):
    config = load_config(config_file) if config_file else load_config()
    schedules = {}
    for gateway in get_configured_gateways(config):
        schedules[gateway["section"]] = get_event_schedules(config, gateway["section"])
    return schedules


if __name__ == "__main__":
    print(json.dumps(check_gateways(), indent=2, sort_keys=True))
