import json
import time
from datetime import datetime

try:
    from monitoring.config import load_config
    from monitoring.scheduler import cron_matches
except ImportError:
    from config import load_config
    from scheduler import cron_matches


def _monitor_for_event(event_type):
    if event_type == "disk":
        from monitoring.monitor_disk import check_disk_space
        return "disk", check_disk_space
    if event_type.startswith("gateway_"):
        from monitoring.monitor_gateway import check_gateways
        return "gateway", check_gateways
    if event_type.startswith("interface_"):
        from monitoring.monitor_interface import check_interfaces
        return "interface", check_interfaces
    if event_type.startswith("service_"):
        from monitoring.monitor_service import check_services
        return "service", check_services
    if event_type.startswith("temperature_"):
        from monitoring.monitor_temperature import check_temperatures
        return "temperature", check_temperatures
    if event_type.startswith("bandwidth_"):
        from monitoring.monitor_bandwidth import check_bandwidth
        return "bandwidth", check_bandwidth
    return None, None


def due_events(config, when=None):
    if when is None:
        when = datetime.now()
    events = []
    for event_type in config.event_names():
        if not config.event_enabled(event_type):
            continue
        for expression in config.event_crons(event_type):
            if cron_matches(expression, when):
                events.append({
                    "event_type": event_type,
                    "cron": expression
                })
    return events


def run_due_monitors(config_file=None, when=None):
    started = time.time()
    config = load_config(config_file) if config_file else load_config()
    executed_monitors = set()
    results = []

    for event in due_events(config, when):
        monitor_name, monitor_func = _monitor_for_event(event["event_type"])
        if monitor_func is None:
            results.append({
                "event_type": event["event_type"],
                "cron": event["cron"],
                "status": "SKIPPED",
                "reason": "no monitor registered for event"
            })
            continue
        if monitor_name in executed_monitors:
            results.append({
                "event_type": event["event_type"],
                "cron": event["cron"],
                "monitor": monitor_name,
                "status": "SKIPPED",
                "reason": "monitor already executed in this run"
            })
            continue
        try:
            monitor_result = monitor_func(config_file)
            executed_monitors.add(monitor_name)
            results.append({
                "event_type": event["event_type"],
                "cron": event["cron"],
                "monitor": monitor_name,
                "status": "SUCCESS",
                "result": monitor_result
            })
        except Exception as exc:
            results.append({
                "event_type": event["event_type"],
                "cron": event["cron"],
                "monitor": monitor_name,
                "status": "FAILURE",
                "error": repr(exc)
            })

    return {
        "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "due_events": len(results),
        "executed_monitors": sorted(executed_monitors),
        "execution_time": round(time.time() - started, 3),
        "results": results
    }


if __name__ == "__main__":
    print(json.dumps(run_due_monitors(), indent=2, sort_keys=True))
