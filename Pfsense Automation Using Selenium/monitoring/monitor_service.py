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
    from monitoring.service_provider import STATUS_ERROR, STATUS_RUNNING, STATUS_STOPPED, STATUS_UNKNOWN, get_service_status, normalize_service_status
except ImportError:
    from config import load_config
    from listener.event_context import EventContext
    from listener.listener import dispatch_event
    from notification import send_notification
    from scheduler import get_event_schedules
    from service_provider import STATUS_ERROR, STATUS_RUNNING, STATUS_STOPPED, STATUS_UNKNOWN, get_service_status, normalize_service_status


SERVICE_PREFIX = "service_"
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
        log_file = _project_path(_event_value(config, section, "monitor_log_file", "monitoring/service_monitor.log"))
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        logger = _LOGGER_CACHE.get(log_file)
        if logger is None:
            logger = logging.getLogger("monitoring.service.{0}".format(abs(hash(log_file))))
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


def get_configured_services(config):
    services = []
    for section in config.event_names():
        if not section.startswith(SERVICE_PREFIX):
            continue
        service_name = _event_value(config, section, "service_name", section[len(SERVICE_PREFIX):])
        services.append({
            "section": section,
            "service_name": service_name,
            "enabled": config.event_enabled(section)
        })
    return services


def alert_id_for_service(service_name):
    text = str(service_name).strip().replace(" ", "_").replace("/", "_").replace("\\", "_")
    if not text:
        text = "unknown"
    return "service_{0}".format(text)


def _should_send_alert(service_state, now_epoch, cooldown):
    last_alert = float(service_state.get("last_alert_epoch", 0))
    return last_alert <= 0 or cooldown <= 0 or (now_epoch - last_alert) >= cooldown


def _notification_values(config, section, service_name, status_info, alert_id, hostname):
    return {
        "alert_id": alert_id,
        "service_name": service_name,
        "status": status_info.get("status", STATUS_UNKNOWN),
        "hostname": hostname,
        "timestamp": _timestamp(),
        "cooldown": config.event_cooldown(section),
        "details": status_info
    }


def _dispatch_listener_event(event_type, service_name, status, severity, notification_result, source_monitor="monitor_service"):
    try:
        context = EventContext(
            event_type=event_type,
            severity=severity,
            status=status,
            source_monitor=source_monitor,
            notification_id=(notification_result or {}).get("notification_id"),
            metadata={
                "service_name": service_name,
                "notification_result": notification_result
            }
        )
        return dispatch_event(context)
    except Exception as exc:
        return {
            "success": False,
            "error": repr(exc)
        }


def _send_service_alert(config, section, service_name, status_info, alert_id, hostname):
    values = _notification_values(config, section, service_name, status_info, alert_id, hostname)
    return send_notification(
        event_type=section,
        title=_format_template(_event_value(config, section, "alert_title", "Service Down"), values),
        message=_format_template(
            _event_value(
                config,
                section,
                "alert_message",
                "Hostname: {hostname} | Service: {service_name} | Status: {status} | Time: {timestamp}"
            ),
            values
        ),
        severity="critical",
        metadata=values
    )


def _send_service_recovery(config, section, service_name, status_info, alert_id, hostname):
    values = _notification_values(config, section, service_name, status_info, alert_id, hostname)
    return send_notification(
        event_type=section,
        title=_format_template(_event_value(config, section, "recovery_title", "Service Restored"), values),
        message=_format_template(
            _event_value(
                config,
                section,
                "recovery_message",
                "Hostname: {hostname} | Service: {service_name} | Status: {status} | Time: {timestamp}"
            ),
            values
        ),
        severity="info",
        metadata=values
    )


def check_services(config_file=None):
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

    for service in get_configured_services(config):
        section = service["section"]
        service_name = service["service_name"]
        alert_id = alert_id_for_service(service_name)
        state_file = _project_path(_event_value(config, section, "state_file", "monitoring/state/service_state.json"))
        state = _load_state(state_file)
        service_state = state.get(service_name, {})
        if not service_state and alert_id in state:
            service_state = state.get(alert_id, {})
        if alert_id in state and alert_id != service_name:
            state.pop(alert_id, None)

        notification_result = None
        listener_result = None
        alert_generated = False
        alert_suppressed = False
        recovery_generated = False
        error = None
        item_started = time.time()

        if not service["enabled"]:
            _log(config, section, {
                "event": section,
                "alert_id": alert_id,
                "service": service_name,
                "enabled": False,
                "alert_generated": False,
                "alert_suppressed": True,
                "recovery_generated": False,
                "reason": "service monitor disabled",
                "execution_time": round(time.time() - item_started, 3)
            })
            summary["suppressed"] += 1
            continue

        summary["checked"] += 1
        status_info = get_service_status(service_name)
        status = normalize_service_status(status_info.get("status"))
        was_alerting = bool(service_state.get("alerting", False))

        if status == STATUS_STOPPED:
            if config.event_immediate(section) and _should_send_alert(service_state, now_epoch, config.event_cooldown(section)):
                notification_result = _send_service_alert(config, section, service_name, status_info, alert_id, hostname)
                listener_result = _dispatch_listener_event("service_down", service_name, status, "critical", notification_result)
                alert_generated = True
                summary["alerts"] += 1
                service_state["last_alert_epoch"] = now_epoch
                service_state["last_alert_timestamp"] = _timestamp()
            else:
                alert_suppressed = True
                summary["suppressed"] += 1
            service_state["alerting"] = True
        elif status == STATUS_RUNNING:
            if was_alerting:
                if config.event_immediate(section):
                    notification_result = _send_service_recovery(config, section, service_name, status_info, alert_id, hostname)
                    listener_result = _dispatch_listener_event("service_up", service_name, status, "info", notification_result)
                    recovery_generated = True
                    summary["recoveries"] += 1
                service_state["alerting"] = False
                service_state["last_recovery_epoch"] = now_epoch
                service_state["last_recovery_timestamp"] = _timestamp()
        elif status == STATUS_ERROR:
            summary["errors"] += 1
            error = status_info.get("error") or "service provider returned ERROR"

        service_state["service_name"] = service_name
        service_state["last_status"] = status
        state[service_name] = service_state
        _save_state(state_file, state)

        record = {
            "event": section,
            "alert_id": alert_id,
            "service": service_name,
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
            "service": service_name,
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
    for service in get_configured_services(config):
        schedules[service["section"]] = get_event_schedules(config, service["section"])
    return schedules


if __name__ == "__main__":
    print(json.dumps(check_services(), indent=2, sort_keys=True))
