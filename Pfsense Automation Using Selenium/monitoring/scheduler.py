import re
from datetime import datetime, timedelta


CRON_RANGES = (
    (0, 59),
    (0, 23),
    (1, 31),
    (1, 12),
    (0, 7),
)


def _expand_part(part, min_value, max_value):
    values = set()
    for token in str(part).split(","):
        token = token.strip()
        if not token:
            return None
        step = 1
        if "/" in token:
            token, step_text = token.split("/", 1)
            if not step_text.isdigit() or int(step_text) <= 0:
                return None
            step = int(step_text)
        if token == "*":
            start, end = min_value, max_value
        elif "-" in token:
            start_text, end_text = token.split("-", 1)
            if not start_text.isdigit() or not end_text.isdigit():
                return None
            start, end = int(start_text), int(end_text)
        elif token.isdigit():
            start = end = int(token)
        else:
            return None
        if start < min_value or end > max_value or start > end:
            return None
        values.update(range(start, end + 1, step))
    if max_value == 7 and 7 in values:
        values.add(0)
    return values


def validate_cron_expression(expression):
    parts = str(expression).strip().split()
    if len(parts) != 5:
        return False
    for index, part in enumerate(parts):
        min_value, max_value = CRON_RANGES[index]
        if _expand_part(part, min_value, max_value) is None:
            return False
    return True


def cron_matches(expression, when=None):
    if when is None:
        when = datetime.now()
    parts = str(expression).strip().split()
    if len(parts) != 5:
        return False
    expanded = []
    for index, part in enumerate(parts):
        min_value, max_value = CRON_RANGES[index]
        values = _expand_part(part, min_value, max_value)
        if values is None:
            return False
        expanded.append(values)
    cron_weekday = (when.weekday() + 1) % 7
    return (
        when.minute in expanded[0]
        and when.hour in expanded[1]
        and when.day in expanded[2]
        and when.month in expanded[3]
        and cron_weekday in expanded[4]
    )


def next_execution(expression, after=None, search_minutes=525600):
    if after is None:
        after = datetime.now()
    if not validate_cron_expression(expression):
        return None
    candidate = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
    for _ in range(search_minutes):
        if cron_matches(expression, candidate):
            return candidate
        candidate += timedelta(minutes=1)
    return None


def validate_event_schedules(config, event_type):
    results = []
    for expression in config.event_crons(event_type):
        results.append({
            "event_type": event_type,
            "cron": expression,
            "valid": validate_cron_expression(expression),
            "next_execution": next_execution(expression)
        })
    return results


def get_event_schedules(config, event_type, valid_only=True):
    schedules = validate_event_schedules(config, event_type)
    if valid_only:
        return [item["cron"] for item in schedules if item["valid"]]
    return schedules


def get_all_schedules(config, valid_only=True):
    schedules = {}
    for event_type in config.event_names():
        schedules[event_type] = get_event_schedules(config, event_type, valid_only)
    return schedules
