import json
import logging
import logging.handlers
import os
import socket
import time
from datetime import datetime

try:
    from monitoring.bandwidth_provider import STATUS_ERROR, STATUS_OK, STATUS_UNKNOWN, get_bandwidth_statistics, normalize_bandwidth_statistics
    from monitoring.config import load_config
    from monitoring.listener.event_context import EventContext
    from monitoring.listener.listener import dispatch_event
    from monitoring.notification import send_notification
    from monitoring.scheduler import get_event_schedules
except ImportError:
    from bandwidth_provider import STATUS_ERROR, STATUS_OK, STATUS_UNKNOWN, get_bandwidth_statistics, normalize_bandwidth_statistics
    from config import load_config
    from listener.event_context import EventContext
    from listener.listener import dispatch_event
    from notification import send_notification
    from scheduler import get_event_schedules


BANDWIDTH_PREFIX = "bandwidth_"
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
        log_file = _project_path(_event_value(config, section, "monitor_log_file", "monitoring/bandwidth_monitor.log"))
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        logger = _LOGGER_CACHE.get(log_file)
        if logger is None:
            logger = logging.getLogger("monitoring.bandwidth.{0}".format(abs(hash(log_file))))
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


def get_configured_bandwidth_interfaces(config):
    interfaces = []
    for section in config.event_names():
        if not section.startswith(BANDWIDTH_PREFIX):
            continue
        interface_name = _event_value(config, section, "interface_name", section[len(BANDWIDTH_PREFIX):])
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
    return "bandwidth_{0}".format(text)


def _should_send_alert(interface_state, now_epoch, cooldown):
    last_alert = float(interface_state.get("last_alert_epoch", 0))
    return last_alert <= 0 or cooldown <= 0 or (now_epoch - last_alert) >= cooldown


def _severity_for_bandwidth(config, section, bandwidth):
    warning_threshold = _event_float(config, section, "warning_threshold_mbps", 500)
    critical_threshold = _event_float(config, section, "critical_threshold_mbps", 900)
    if bandwidth >= critical_threshold:
        return "critical", critical_threshold, "bandwidth_critical"
    if bandwidth >= warning_threshold:
        return "warning", warning_threshold, "bandwidth_warning"
    return "info", warning_threshold, "bandwidth_normal"


def _limit_top_clients(config, section, clients):
    count = _event_int(config, section, "top_clients", 10)
    if count <= 0:
        return []
    return list(clients or [])[:count]


def _notification_values(config, section, interface_name, stats, severity, threshold, alert_id, hostname):
    return {
        "alert_id": alert_id,
        "interface_name": interface_name,
        "bandwidth": stats.get("bandwidth_mbps"),
        "bandwidth_mbps": stats.get("bandwidth_mbps"),
        "download_mbps": stats.get("download_mbps"),
        "upload_mbps": stats.get("upload_mbps"),
        "top_clients": _limit_top_clients(config, section, stats.get("top_clients")),
        "severity": severity,
        "threshold": threshold,
        "hostname": hostname,
        "timestamp": _timestamp(),
        "cooldown": config.event_cooldown(section),
        "details": stats
    }


def _dispatch_listener_event(event_type, interface_name, bandwidth, severity, top_clients, notification_result, source_monitor="monitor_bandwidth"):
    try:
        context = EventContext(
            event_type=event_type,
            severity=severity,
            status=event_type,
            source_monitor=source_monitor,
            notification_id=(notification_result or {}).get("notification_id"),
            metadata={
                "interface_name": interface_name,
                "bandwidth_mbps": bandwidth,
                "top_clients": top_clients,
                "notification_result": notification_result
            }
        )
        return dispatch_event(context)
    except Exception as exc:
        return {
            "success": False,
            "error": repr(exc)
        }


def _send_bandwidth_alert(config, section, interface_name, stats, severity, threshold, alert_id, hostname):
    values = _notification_values(config, section, interface_name, stats, severity, threshold, alert_id, hostname)
    return send_notification(
        event_type=section,
        title=_format_template(_event_value(config, section, "alert_title", "High Bandwidth Usage"), values),
        message=_format_template(
            _event_value(
                config,
                section,
                "alert_message",
                "Hostname: {hostname} | Interface: {interface_name} | Usage: {bandwidth} Mbps | Severity: {severity} | Time: {timestamp}"
            ),
            values
        ),
        severity=severity,
        metadata=values
    )


def _send_bandwidth_recovery(config, section, interface_name, stats, threshold, alert_id, hostname):
    values = _notification_values(config, section, interface_name, stats, "info", threshold, alert_id, hostname)
    return send_notification(
        event_type=section,
        title=_format_template(_event_value(config, section, "recovery_title", "Bandwidth Normal"), values),
        message=_format_template(
            _event_value(
                config,
                section,
                "recovery_message",
                "Hostname: {hostname} | Interface: {interface_name} | Usage: {bandwidth} Mbps | Time: {timestamp}"
            ),
            values
        ),
        severity="info",
        metadata=values
    )


def check_bandwidth(config_file=None):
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

    for item in get_configured_bandwidth_interfaces(config):
        section = item["section"]
        interface_name = item["interface_name"]
        alert_id = alert_id_for_interface(interface_name)
        state_file = _project_path(_event_value(config, section, "state_file", "monitoring/state/bandwidth_state.json"))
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
        bandwidth = None
        severity = "info"
        threshold = _event_float(config, section, "warning_threshold_mbps", 500)
        status = STATUS_UNKNOWN
        top_clients = []

        if not item["enabled"]:
            _log(config, section, {
                "event": section,
                "alert_id": alert_id,
                "interface": interface_name,
                "enabled": False,
                "alert_generated": False,
                "alert_suppressed": True,
                "recovery_generated": False,
                "reason": "bandwidth monitor disabled",
                "execution_time": round(time.time() - item_started, 3)
            })
            summary["suppressed"] += 1
            continue

        summary["checked"] += 1
        stats = normalize_bandwidth_statistics(get_bandwidth_statistics(interface_name))
        status = stats.get("status", STATUS_UNKNOWN)
        bandwidth = stats.get("bandwidth_mbps")
        top_clients = _limit_top_clients(config, section, stats.get("top_clients"))
        was_alerting = bool(interface_state.get("alerting", False))

        if status == STATUS_OK:
            severity, threshold, listener_event = _severity_for_bandwidth(config, section, bandwidth)
            is_alerting = severity in ("warning", "critical")
            if is_alerting:
                if config.event_immediate(section) and _should_send_alert(interface_state, now_epoch, config.event_cooldown(section)):
                    notification_result = _send_bandwidth_alert(config, section, interface_name, stats, severity, threshold, alert_id, hostname)
                    listener_result = _dispatch_listener_event(listener_event, interface_name, bandwidth, severity, top_clients, notification_result)
                    alert_generated = True
                    summary["alerts"] += 1
                    interface_state["last_alert_epoch"] = now_epoch
                    interface_state["last_alert_timestamp"] = _timestamp()
                else:
                    alert_suppressed = True
                    summary["suppressed"] += 1
                interface_state["alerting"] = True
            elif was_alerting:
                if config.event_immediate(section):
                    notification_result = _send_bandwidth_recovery(config, section, interface_name, stats, threshold, alert_id, hostname)
                    listener_result = _dispatch_listener_event("bandwidth_normal", interface_name, bandwidth, "info", top_clients, notification_result)
                    recovery_generated = True
                    summary["recoveries"] += 1
                interface_state["alerting"] = False
                interface_state["last_recovery_epoch"] = now_epoch
                interface_state["last_recovery_timestamp"] = _timestamp()
        elif status == STATUS_ERROR:
            summary["errors"] += 1
            error = stats.get("error") or "bandwidth provider returned ERROR"

        interface_state["interface_name"] = interface_name
        interface_state["last_bandwidth"] = bandwidth
        interface_state["last_status"] = status
        interface_state["last_severity"] = severity
        interface_state["last_top_clients"] = top_clients
        state[interface_name] = interface_state
        _save_state(state_file, state)

        record = {
            "event": section,
            "alert_id": alert_id,
            "interface": interface_name,
            "bandwidth": bandwidth,
            "severity": severity,
            "status": status,
            "top_clients": top_clients,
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
            "bandwidth": bandwidth,
            "severity": severity,
            "status": status,
            "top_clients": top_clients,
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
    for item in get_configured_bandwidth_interfaces(config):
        schedules[item["section"]] = get_event_schedules(config, item["section"])
    return schedules


if __name__ == "__main__":
    print(json.dumps(check_bandwidth(), indent=2, sort_keys=True))
