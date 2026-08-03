import json
import logging
import logging.handlers
import os
import socket
import time
from datetime import datetime

try:
    from monitoring.config import load_config
    from monitoring.interface_provider import STATUS_DOWN, STATUS_ERROR, STATUS_UNKNOWN, STATUS_UP, get_interface_status, normalize_interface_status
    from monitoring.listener.event_context import EventContext
    from monitoring.listener.listener import dispatch_event
    from monitoring.notification import send_notification
    from monitoring.scheduler import get_event_schedules
except ImportError:
    from config import load_config
    from interface_provider import STATUS_DOWN, STATUS_ERROR, STATUS_UNKNOWN, STATUS_UP, get_interface_status, normalize_interface_status
    from listener.event_context import EventContext
    from listener.listener import dispatch_event
    from notification import send_notification
    from scheduler import get_event_schedules


INTERFACE_PREFIX = "interface_"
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
        log_file = _project_path(_event_value(config, section, "monitor_log_file", "monitoring/interface_monitor.log"))
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        logger = _LOGGER_CACHE.get(log_file)
        if logger is None:
            logger = logging.getLogger("monitoring.interface.{0}".format(abs(hash(log_file))))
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


def get_configured_interfaces(config):
    interfaces = []
    for section in config.event_names():
        if not section.startswith(INTERFACE_PREFIX):
            continue
        interface_name = _event_value(config, section, "interface_name", section[len(INTERFACE_PREFIX):])
        interfaces.append({
            "section": section,
            "interface_name": interface_name,
            "enabled": config.event_enabled(section)
        })
    return interfaces


def alert_id_for_interface(interface_name):
    text = str(interface_name).strip().replace(" ", "_").replace("/", "_").replace("\\", "_")
    if not text:
        text = "unknown"
    return "interface_{0}".format(text)


def _should_send_alert(interface_state, now_epoch, cooldown):
    last_alert = float(interface_state.get("last_alert_epoch", 0))
    return last_alert <= 0 or cooldown <= 0 or (now_epoch - last_alert) >= cooldown


def _notification_values(config, section, interface_name, status_info, alert_id, hostname):
    return {
        "alert_id": alert_id,
        "interface_name": interface_name,
        "status": status_info.get("status", STATUS_UNKNOWN),
        "hostname": hostname,
        "timestamp": _timestamp(),
        "cooldown": config.event_cooldown(section),
        "details": status_info
    }


def _dispatch_listener_event(event_type, interface_name, status, severity, notification_result, source_monitor="monitor_interface"):
    try:
        context = EventContext(
            event_type=event_type,
            severity=severity,
            status=status,
            source_monitor=source_monitor,
            notification_id=(notification_result or {}).get("notification_id"),
            metadata={
                "interface_name": interface_name,
                "notification_result": notification_result
            }
        )
        return dispatch_event(context)
    except Exception as exc:
        return {
            "success": False,
            "error": repr(exc)
        }


def _send_interface_alert(config, section, interface_name, status_info, alert_id, hostname):
    values = _notification_values(config, section, interface_name, status_info, alert_id, hostname)
    return send_notification(
        event_type=section,
        title=_format_template(_event_value(config, section, "alert_title", "Interface Down"), values),
        message=_format_template(
            _event_value(
                config,
                section,
                "alert_message",
                "Hostname: {hostname} | Interface: {interface_name} | Status: {status} | Time: {timestamp}"
            ),
            values
        ),
        severity="critical",
        metadata=values
    )


def _send_interface_recovery(config, section, interface_name, status_info, alert_id, hostname):
    values = _notification_values(config, section, interface_name, status_info, alert_id, hostname)
    return send_notification(
        event_type=section,
        title=_format_template(_event_value(config, section, "recovery_title", "Interface Restored"), values),
        message=_format_template(
            _event_value(
                config,
                section,
                "recovery_message",
                "Hostname: {hostname} | Interface: {interface_name} | Status: {status} | Time: {timestamp}"
            ),
            values
        ),
        severity="info",
        metadata=values
    )


def check_interfaces(config_file=None):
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

    for interface in get_configured_interfaces(config):
        section = interface["section"]
        interface_name = interface["interface_name"]
        alert_id = alert_id_for_interface(interface_name)
        state_file = _project_path(_event_value(config, section, "state_file", "monitoring/state/interface_state.json"))
        state = _load_state(state_file)
        interface_state = state.get(interface_name, {})
        if not interface_state and alert_id in state:
            interface_state = state.get(alert_id, {})
        if alert_id in state and alert_id != interface_name:
            state.pop(alert_id, None)

        notification_result = None
        listener_result = None
        alert_generated = False
        alert_suppressed = False
        recovery_generated = False
        error = None
        item_started = time.time()

        if not interface["enabled"]:
            _log(config, section, {
                "event": section,
                "alert_id": alert_id,
                "interface": interface_name,
                "enabled": False,
                "alert_generated": False,
                "alert_suppressed": True,
                "recovery_generated": False,
                "reason": "interface monitor disabled",
                "execution_time": round(time.time() - item_started, 3)
            })
            summary["suppressed"] += 1
            continue

        summary["checked"] += 1
        status_info = get_interface_status(interface_name)
        status = normalize_interface_status(status_info.get("status"))
        was_alerting = bool(interface_state.get("alerting", False))

        if status == STATUS_DOWN:
            if config.event_immediate(section) and _should_send_alert(interface_state, now_epoch, config.event_cooldown(section)):
                notification_result = _send_interface_alert(config, section, interface_name, status_info, alert_id, hostname)
                listener_result = _dispatch_listener_event("interface_down", interface_name, status, "critical", notification_result)
                alert_generated = True
                summary["alerts"] += 1
                interface_state["last_alert_epoch"] = now_epoch
                interface_state["last_alert_timestamp"] = _timestamp()
            else:
                alert_suppressed = True
                summary["suppressed"] += 1
            interface_state["alerting"] = True
        elif status == STATUS_UP:
            if was_alerting:
                if config.event_immediate(section):
                    notification_result = _send_interface_recovery(config, section, interface_name, status_info, alert_id, hostname)
                    listener_result = _dispatch_listener_event("interface_up", interface_name, status, "info", notification_result)
                    recovery_generated = True
                    summary["recoveries"] += 1
                interface_state["alerting"] = False
                interface_state["last_recovery_epoch"] = now_epoch
                interface_state["last_recovery_timestamp"] = _timestamp()
        elif status == STATUS_ERROR:
            summary["errors"] += 1
            error = status_info.get("error") or "interface provider returned ERROR"

        interface_state["interface_name"] = interface_name
        interface_state["last_status"] = status
        state[interface_name] = interface_state
        _save_state(state_file, state)

        record = {
            "event": section,
            "alert_id": alert_id,
            "interface": interface_name,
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
            "interface": interface_name,
            "alert_id": alert_id,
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
    for interface in get_configured_interfaces(config):
        schedules[interface["section"]] = get_event_schedules(config, interface["section"])
    return schedules


if __name__ == "__main__":
    print(json.dumps(check_interfaces(), indent=2, sort_keys=True))
