import json
import logging
import logging.handlers
import os
import shutil
import socket
from datetime import datetime

try:
    from monitoring.config import load_config
    from monitoring.notification import send_notification
    from monitoring.scheduler import get_event_schedules
except ImportError:
    from config import load_config
    from notification import send_notification
    from scheduler import get_event_schedules


EVENT_TYPE = "disk"
_LOGGER_CACHE = {}


def _timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _project_path(path):
    if os.path.isabs(path):
        return path
    project_root = os.path.dirname(os.path.dirname(__file__))
    return os.path.join(project_root, path)


def _split_list(value):
    items = []
    for item in str(value or "").replace(";", ",").split(","):
        item = item.strip()
        if item:
            items.append(item)
    return items


def _event_value(config, name, default=None):
    return config.event_config(EVENT_TYPE).get(name, default)


def _event_int(config, name, default):
    try:
        return int(str(_event_value(config, name, default)).strip())
    except (TypeError, ValueError):
        return default


def get_configured_filesystems(config):
    return _split_list(_event_value(config, "filesystems", "/"))


def alert_id_for_filesystem(filesystem):
    text = str(filesystem).strip().replace("\\", "/").strip("/")
    if not text:
        text = "root"
    text = text.replace(":", "").replace("/", "_").replace(" ", "_")
    return "disk_{0}".format(text)


def human_readable_size(size_bytes):
    size = float(size_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if size < 1024 or unit == "PB":
            return "{0:.2f} {1}".format(size, unit)
        size = size / 1024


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


def _log(config, record):
    try:
        log_file = _project_path(_event_value(config, "monitor_log_file", "monitoring/disk_monitor.log"))
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        logger = _LOGGER_CACHE.get(log_file)
        if logger is None:
            logger = logging.getLogger("monitoring.disk.{0}".format(abs(hash(log_file))))
            logger.setLevel(logging.INFO)
            logger.propagate = False
            handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=_event_int(config, "monitor_log_max_bytes", config.log_max_bytes()),
                backupCount=_event_int(config, "monitor_log_backup_count", config.log_backup_count()),
                encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
            _LOGGER_CACHE[log_file] = logger
        record["timestamp"] = record.get("timestamp", _timestamp())
        logger.info(json.dumps(record, sort_keys=True))
    except Exception:
        pass


def read_disk_usage(filesystem):
    usage = shutil.disk_usage(filesystem)
    used_percent = round((float(usage.used) / float(usage.total)) * 100, 2)
    free_percent = round((float(usage.free) / float(usage.total)) * 100, 2)
    return {
        "filesystem": filesystem,
        "total_bytes": usage.total,
        "used_bytes": usage.used,
        "free_bytes": usage.free,
        "available_bytes": usage.free,
        "total_human": human_readable_size(usage.total),
        "used_human": human_readable_size(usage.used),
        "free_human": human_readable_size(usage.free),
        "available_human": human_readable_size(usage.free),
        "used_percent": used_percent,
        "free_percent": free_percent
    }


def _should_send_alert(fs_state, now_epoch, cooldown):
    last_alert = float(fs_state.get("last_alert_epoch", 0))
    return last_alert <= 0 or cooldown <= 0 or (now_epoch - last_alert) >= cooldown


def _format_template(template, values):
    try:
        return str(template).format(**values)
    except Exception:
        return str(template)


def _severity_for_usage(config, used_percent):
    warning_threshold = config.event_threshold(EVENT_TYPE, 70)
    critical_threshold = float(_event_value(config, "critical_threshold", 90))
    if used_percent >= critical_threshold:
        return "critical", critical_threshold
    return "warning", warning_threshold


def _notification_values(usage, threshold, hostname, alert_id):
    values = dict(usage)
    values.update({
        "threshold": threshold,
        "hostname": hostname,
        "timestamp": _timestamp(),
        "alert_id": alert_id
    })
    return values


def _send_disk_alert(config, usage, threshold, hostname, alert_id, severity):
    values = _notification_values(usage, threshold, hostname, alert_id)
    return send_notification(
        event_type=EVENT_TYPE,
        title=_format_template(_event_value(config, "alert_title", "Low Disk Space"), values),
        message=_format_template(
            _event_value(
                config,
                "alert_message",
                "Hostname: {hostname} | Filesystem: {filesystem} | Used: {used_percent}% | Threshold: {threshold}% | Available: {available_human} | Time: {timestamp}"
            ),
            values
        ),
        severity=severity,
        metadata=values
    )


def _send_disk_recovery(config, usage, threshold, hostname, alert_id):
    values = _notification_values(usage, threshold, hostname, alert_id)
    return send_notification(
        event_type=EVENT_TYPE,
        title=_format_template(_event_value(config, "recovery_title", "Disk Space Recovered"), values),
        message=_format_template(
            _event_value(
                config,
                "recovery_message",
                "Hostname: {hostname} | Filesystem: {filesystem} | Used: {used_percent}% | Threshold: {threshold}% | Available: {available_human} | Time: {timestamp}"
            ),
            values
        ),
        severity="info",
        metadata=values
    )


def check_disk_space(config_file=None):
    config = load_config(config_file) if config_file else load_config()
    threshold = config.event_threshold(EVENT_TYPE, _event_value(config, "warning_threshold", 70))
    cooldown = config.event_cooldown(EVENT_TYPE)
    state_file = _project_path(_event_value(config, "state_file", "monitoring/state/disk_state.json"))
    state = _load_state(state_file)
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

    if not config.event_enabled(EVENT_TYPE):
        _log(config, {
            "event": EVENT_TYPE,
            "enabled": False,
            "alert_generated": False,
            "alert_suppressed": True,
            "reason": "disk monitor disabled"
        })
        return summary

    for filesystem in get_configured_filesystems(config):
        summary["checked"] += 1
        alert_id = alert_id_for_filesystem(filesystem)
        try:
            usage = read_disk_usage(filesystem)
        except Exception as exc:
            _log(config, {
                "event": EVENT_TYPE,
                "alert_id": alert_id,
                "filesystem": filesystem,
                "threshold": threshold,
                "alert_generated": False,
                "alert_suppressed": True,
                "recovery_generated": False,
                "error": repr(exc)
            })
            summary["errors"] += 1
            summary["results"].append({"filesystem": filesystem, "alert_id": alert_id, "success": False, "error": repr(exc)})
            continue

        fs_state = state.get(alert_id, {})
        was_alerting = bool(fs_state.get("alerting", False))
        is_alerting = usage["used_percent"] >= threshold
        severity, active_threshold = _severity_for_usage(config, usage["used_percent"])
        notification_result = None
        alert_generated = False
        alert_suppressed = False
        recovery_generated = False

        if is_alerting:
            if config.event_immediate(EVENT_TYPE) and _should_send_alert(fs_state, now_epoch, cooldown):
                notification_result = _send_disk_alert(config, usage, active_threshold, hostname, alert_id, severity)
                alert_generated = True
                summary["alerts"] += 1
                fs_state["last_alert_epoch"] = now_epoch
                fs_state["last_alert_timestamp"] = _timestamp()
            else:
                alert_suppressed = True
                summary["suppressed"] += 1
            fs_state["alerting"] = True
        elif was_alerting:
            if config.event_immediate(EVENT_TYPE):
                notification_result = _send_disk_recovery(config, usage, threshold, hostname, alert_id)
                recovery_generated = True
                summary["recoveries"] += 1
            fs_state["alerting"] = False
            fs_state["last_recovery_epoch"] = now_epoch
            fs_state["last_recovery_timestamp"] = _timestamp()

        fs_state["filesystem"] = filesystem
        state[alert_id] = fs_state
        _log(config, {
            "event": EVENT_TYPE,
            "alert_id": alert_id,
            "filesystem": filesystem,
            "usage": usage["used_percent"],
            "free_percent": usage["free_percent"],
            "available_bytes": usage["available_bytes"],
            "available_human": usage["available_human"],
            "threshold": threshold,
            "active_threshold": active_threshold,
            "severity": severity if is_alerting else "info",
            "alert_generated": alert_generated,
            "alert_suppressed": alert_suppressed,
            "recovery_generated": recovery_generated,
            "notification_result": notification_result
        })
        summary["results"].append({
            "filesystem": filesystem,
            "alert_id": alert_id,
            "usage": usage,
            "threshold": threshold,
            "active_threshold": active_threshold,
            "severity": severity if is_alerting else "info",
            "alert_generated": alert_generated,
            "alert_suppressed": alert_suppressed,
            "recovery_generated": recovery_generated,
            "notification_result": notification_result
        })

    _save_state(state_file, state)
    return summary


def get_schedules(config_file=None):
    config = load_config(config_file) if config_file else load_config()
    return get_event_schedules(config, EVENT_TYPE)


if __name__ == "__main__":
    print(json.dumps(check_disk_space(), indent=2, sort_keys=True))
