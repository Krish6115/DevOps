import json
import logging
import logging.handlers
import os
import socket
import time
from datetime import datetime

try:
    from monitoring.config import load_config
    from monitoring.listener.event_context import EventContext
    from monitoring.listener.listener import dispatch_event
    from monitoring.notification import send_notification
    from monitoring.scheduler import get_event_schedules
    from monitoring.temperature_provider import STATUS_ERROR, STATUS_OK, STATUS_UNKNOWN, get_temperature, normalize_temperature
except ImportError:
    from config import load_config
    from listener.event_context import EventContext
    from listener.listener import dispatch_event
    from notification import send_notification
    from scheduler import get_event_schedules
    from temperature_provider import STATUS_ERROR, STATUS_OK, STATUS_UNKNOWN, get_temperature, normalize_temperature


TEMPERATURE_PREFIX = "temperature_"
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


def _event_float(config, section, name, default):
    try:
        return float(str(_event_value(config, section, name, default)).strip())
    except (TypeError, ValueError):
        return float(default)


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
        log_file = _project_path(_event_value(config, section, "monitor_log_file", "monitoring/temperature_monitor.log"))
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        logger = _LOGGER_CACHE.get(log_file)
        if logger is None:
            logger = logging.getLogger("monitoring.temperature.{0}".format(abs(hash(log_file))))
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


def get_configured_sensors(config):
    sensors = []
    for section in config.event_names():
        if not section.startswith(TEMPERATURE_PREFIX):
            continue
        sensor_name = _event_value(config, section, "sensor_name", section[len(TEMPERATURE_PREFIX):])
        sensors.append({
            "section": section,
            "sensor_name": sensor_name,
            "enabled": config.event_enabled(section)
        })
    return sensors


def alert_id_for_sensor(sensor_name):
    text = str(sensor_name).strip().replace(" ", "_").replace("/", "_").replace("\\", "_")
    if not text:
        text = "unknown"
    return "temperature_{0}".format(text)


def _should_send_alert(sensor_state, now_epoch, cooldown):
    last_alert = float(sensor_state.get("last_alert_epoch", 0))
    return last_alert <= 0 or cooldown <= 0 or (now_epoch - last_alert) >= cooldown


def _severity_for_temperature(config, section, temperature):
    warning_threshold = _event_float(config, section, "warning_threshold", 70)
    critical_threshold = _event_float(config, section, "critical_threshold", 85)
    if temperature >= critical_threshold:
        return "critical", critical_threshold, "temperature_critical"
    if temperature >= warning_threshold:
        return "warning", warning_threshold, "temperature_warning"
    return "info", warning_threshold, "temperature_normal"


def _notification_values(config, section, sensor_name, temperature, severity, threshold, alert_id, hostname, status_info):
    return {
        "alert_id": alert_id,
        "sensor_name": sensor_name,
        "temperature": temperature,
        "severity": severity,
        "threshold": threshold,
        "hostname": hostname,
        "timestamp": _timestamp(),
        "cooldown": config.event_cooldown(section),
        "details": status_info
    }


def _dispatch_listener_event(event_type, sensor_name, temperature, severity, notification_result, source_monitor="monitor_temperature"):
    try:
        context = EventContext(
            event_type=event_type,
            severity=severity,
            status=event_type,
            source_monitor=source_monitor,
            notification_id=(notification_result or {}).get("notification_id"),
            metadata={
                "sensor_name": sensor_name,
                "temperature": temperature,
                "notification_result": notification_result
            }
        )
        return dispatch_event(context)
    except Exception as exc:
        return {
            "success": False,
            "error": repr(exc)
        }


def _send_temperature_alert(config, section, sensor_name, temperature, severity, threshold, alert_id, hostname, status_info):
    values = _notification_values(config, section, sensor_name, temperature, severity, threshold, alert_id, hostname, status_info)
    return send_notification(
        event_type=section,
        title=_format_template(_event_value(config, section, "alert_title", "High Temperature"), values),
        message=_format_template(
            _event_value(
                config,
                section,
                "alert_message",
                "Hostname: {hostname} | Sensor: {sensor_name} | Temperature: {temperature} C | Severity: {severity} | Time: {timestamp}"
            ),
            values
        ),
        severity=severity,
        metadata=values
    )


def _send_temperature_recovery(config, section, sensor_name, temperature, threshold, alert_id, hostname, status_info):
    values = _notification_values(config, section, sensor_name, temperature, "info", threshold, alert_id, hostname, status_info)
    return send_notification(
        event_type=section,
        title=_format_template(_event_value(config, section, "recovery_title", "Temperature Normal"), values),
        message=_format_template(
            _event_value(
                config,
                section,
                "recovery_message",
                "Hostname: {hostname} | Sensor: {sensor_name} | Temperature: {temperature} C | Time: {timestamp}"
            ),
            values
        ),
        severity="info",
        metadata=values
    )


def check_temperatures(config_file=None):
    started = time.time()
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

    for sensor in get_configured_sensors(config):
        section = sensor["section"]
        sensor_name = sensor["sensor_name"]
        alert_id = alert_id_for_sensor(sensor_name)
        state_file = _project_path(_event_value(config, section, "state_file", "monitoring/state/temperature_state.json"))
        state = _load_state(state_file)
        sensor_state = state.get(sensor_name, {})
        if not sensor_state and alert_id in state:
            sensor_state = state.get(alert_id, {})
        if alert_id in state and alert_id != sensor_name:
            state.pop(alert_id, None)

        notification_result = None
        listener_result = None
        alert_generated = False
        alert_suppressed = False
        recovery_generated = False
        error = None
        item_started = time.time()
        temperature = None
        severity = "info"
        threshold = _event_float(config, section, "warning_threshold", 70)
        status = STATUS_UNKNOWN

        if not sensor["enabled"]:
            _log(config, section, {
                "event": section,
                "alert_id": alert_id,
                "sensor": sensor_name,
                "enabled": False,
                "alert_generated": False,
                "alert_suppressed": True,
                "recovery_generated": False,
                "reason": "temperature monitor disabled",
                "execution_time": round(time.time() - item_started, 3)
            })
            summary["suppressed"] += 1
            continue

        summary["checked"] += 1
        status_info = normalize_temperature(get_temperature(sensor_name))
        status = status_info.get("status", STATUS_UNKNOWN)
        temperature = status_info.get("temperature")
        was_alerting = bool(sensor_state.get("alerting", False))

        if status == STATUS_OK:
            severity, threshold, listener_event = _severity_for_temperature(config, section, temperature)
            is_alerting = severity in ("warning", "critical")
            if is_alerting:
                if config.event_immediate(section) and _should_send_alert(sensor_state, now_epoch, config.event_cooldown(section)):
                    notification_result = _send_temperature_alert(config, section, sensor_name, temperature, severity, threshold, alert_id, hostname, status_info)
                    listener_result = _dispatch_listener_event(listener_event, sensor_name, temperature, severity, notification_result)
                    alert_generated = True
                    summary["alerts"] += 1
                    sensor_state["last_alert_epoch"] = now_epoch
                    sensor_state["last_alert_timestamp"] = _timestamp()
                else:
                    alert_suppressed = True
                    summary["suppressed"] += 1
                sensor_state["alerting"] = True
            elif was_alerting:
                if config.event_immediate(section):
                    notification_result = _send_temperature_recovery(config, section, sensor_name, temperature, threshold, alert_id, hostname, status_info)
                    listener_result = _dispatch_listener_event("temperature_normal", sensor_name, temperature, "info", notification_result)
                    recovery_generated = True
                    summary["recoveries"] += 1
                sensor_state["alerting"] = False
                sensor_state["last_recovery_epoch"] = now_epoch
                sensor_state["last_recovery_timestamp"] = _timestamp()
        elif status == STATUS_ERROR:
            summary["errors"] += 1
            error = status_info.get("error") or "temperature provider returned ERROR"

        sensor_state["sensor_name"] = sensor_name
        sensor_state["last_temperature"] = temperature
        sensor_state["last_status"] = status
        sensor_state["last_severity"] = severity
        state[sensor_name] = sensor_state
        _save_state(state_file, state)

        record = {
            "event": section,
            "alert_id": alert_id,
            "sensor": sensor_name,
            "temperature": temperature,
            "severity": severity,
            "status": status,
            "alert_generated": alert_generated,
            "alert_suppressed": alert_suppressed,
            "recovery_generated": recovery_generated,
            "error": error,
            "notification_result": notification_result,
            "listener_result": listener_result,
            "execution_time": round(time.time() - item_started, 3)
        }
        _log(config, section, record)
        summary["results"].append({
            "section": section,
            "sensor": sensor_name,
            "alert_id": alert_id,
            "temperature": temperature,
            "severity": severity,
            "status": status,
            "alert_generated": alert_generated,
            "alert_suppressed": alert_suppressed,
            "recovery_generated": recovery_generated,
            "error": error,
            "notification_result": notification_result,
            "listener_result": listener_result,
            "execution_time": record["execution_time"]
        })

    summary["execution_time"] = round(time.time() - started, 3)
    return summary


def get_schedules(config_file=None):
    config = load_config(config_file) if config_file else load_config()
    schedules = {}
    for sensor in get_configured_sensors(config):
        schedules[sensor["section"]] = get_event_schedules(config, sensor["section"])
    return schedules


if __name__ == "__main__":
    print(json.dumps(check_temperatures(), indent=2, sort_keys=True))
