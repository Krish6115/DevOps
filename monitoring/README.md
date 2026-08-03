# Monitoring & Notification Framework

This package is an independent extension point for pfSense monitoring scripts.
It does not import or modify the Selenium automation modules.

## Architecture

The framework is split into small standard-library modules:

- `notification.ini`
  - Runtime configuration for notification delivery, event settings, headers,
    retry behavior, cron schedules, thresholds, and cooldowns.
- `config.py`
  - Loads `notification.ini` and exposes safe typed accessors.
- `notification.py`
  - Public notification API and centralized curl execution.
- `scheduler.py`
  - Cron parsing, validation, matching, and next-execution helpers.
  - It does not start threads, create a daemon, or run continuously.
- `events.py`
  - Reusable event constants for common monitor categories.
- `utils.py`
  - Small shared utilities such as curl detection.
- `example_usage.py`
  - Minimal example for future monitor scripts.

```text
+-------------------+       +----------------------+       +------------------+
| monitor_*.py      | ----> | notification.py      | ----> | curl executable  |
| disk/gateway/etc. |       | payload/retry/log    |       | notify endpoint  |
+-------------------+       +----------------------+       +------------------+
          |                            |
          v                            v
  notification.ini              notification.log
          |
          v
   scheduler.py helpers
```

Typical notification sequence:

```text
Monitor detects condition
  -> load notification.ini
  -> build versioned JSON payload
  -> run pre-notification hooks
  -> build curl command
  -> execute curl with timeout/retries
  -> parse stdout/stderr and HTTP status
  -> write JSON-line log record
  -> run post-notification hooks
  -> return structured result
```

## Configuration Format

Global notification settings live in `[notification]`:

```ini
[notification]
enabled=true
url=https://ntfy.sh/mytopic
timeout=15
retry_count=2
retry_delay=5
verify_ssl=true
default_severity=info
schema_version=1
message_format=plain
log_level=INFO
log_file=monitoring/notification.log
log_max_bytes=1048576
log_backup_count=5
max_message_length=4000
redact_headers=Authorization,X-Api-Key,X-Auth-Token
headers=
```

Headers can be configured in `[notification_headers]`:

```ini
[notification_headers]
Authorization=Bearer token
X-Priority=default
```

Event sections are arbitrary. Adding a new gateway, interface, service, or
threshold does not require Python code changes:

```ini
[gateway_WAN]
enabled=true
immediate=true
retry_interval=15m
retry_count=3
cooldown=15m
cron1=*/15 * * * *
cron2=0 8 * * *

[service_dhcp]
enabled=true
immediate=true
cron=*/5 * * * *
```

Supported event-level fields include:

- `enabled`
- `immediate`
- `cron`, `cron1`, `cron2`, ...
- `threshold`
- `retry_count`
- `retry_delay`
- `retry_interval`
- `cooldown`

Durations support seconds by default, or suffixes: `s`, `m`, `h`, `d`.

Gateway example:

```ini
[gateway_OPT1]
enabled=true
immediate=true
retry_interval=15m
retry_count=3
cooldown=15m
cron1=*/15 * * * *
cron2=0 8 * * *
```

Disk example:

```ini
[disk]
enabled=true
threshold=70
immediate=true
cron1=*/30 * * * *
cron2=0 8 * * *
```

## Notification API

Future monitors should call:

```python
from monitoring.notification import send_notification

result = send_notification(
    event_type="gateway_WAN",
    title="Gateway Down",
    message="WAN gateway is not responding.",
    severity="critical",
    metadata={"gateway": "WAN"}
)
```

`event_type` maps directly to a section in `notification.ini`. If the section
does not exist, the global notification settings are still used.

Optional arguments are available without breaking older callers:

```python
send_notification(
    event_type,
    title,
    message,
    severity="info",
    metadata=None,
    config_file=None,
    destination_url=None,
    headers=None,
    message_format=None
)
```

Use `destination_url` and `headers` only for special cases. Normal destinations
should stay in `notification.ini`.

## Metadata Format

Metadata is serialized as JSON inside the notification body:

```json
{
  "schema_version": 1,
  "event_type": "gateway_WAN",
  "title": "Gateway Down",
  "message": "WAN gateway is not responding.",
  "message_format": "plain",
  "severity": "critical",
  "metadata": {"gateway": "WAN"},
  "timestamp": "YYYY-MM-DD HH:MM:SS"
}
```

The request is sent as `Content-Type: application/json`.

## Curl Delivery

Notifications are sent through the real `curl` executable using
`subprocess.run()` with list arguments. The framework does not use Python
`requests`.

The framework handles:

- Missing curl executable
- Empty or invalid URL
- Curl timeout
- Non-zero curl exit code
- Non-2xx HTTP status
- Retry exhaustion
- Malformed headers

## Logging

Every notification attempt writes one JSON line to the configured log file.
Each record includes:

- Timestamp
- Event
- Severity
- Destination URL
- Generated curl command
- Exit code
- HTTP status
- Retry number
- Response body
- Success/failure

Logs rotate using Python's built-in `RotatingFileHandler`. Configure:

```ini
log_max_bytes=1048576
log_backup_count=5
```

Sensitive configured headers are redacted in the logged curl command using:

```ini
redact_headers=Authorization,X-Api-Key,X-Auth-Token
```

## Scheduler Helpers

`scheduler.py` provides helper functions only:

```python
from monitoring.config import load_config
from monitoring.scheduler import validate_cron_expression, next_execution

config = load_config()
print(validate_cron_expression("*/15 * * * *"))
print(next_execution("*/15 * * * *"))
```

Future monitor scripts decide when to run and whether to call notification
functions.

## Configuration Reload

Configuration is cached for performance. Reload it explicitly when a long-lived
process should pick up changes:

```python
from monitoring.config import reload_config

reload_config()
```

Short-lived monitor scripts usually do not need this because they start fresh
for each run.

## Creating A New Monitor

A new monitor should be one independent file, for example `monitor_disk.py`:

```python
from monitoring.config import load_config
from monitoring.notification import send_notification


def run():
    config = load_config()
    threshold = config.event_threshold("disk", 70)
    usage = 82
    if usage >= threshold:
        return send_notification(
            event_type="disk",
            title="Low Disk Space",
            message="Disk usage is above threshold.",
            severity="warning",
            metadata={"usage": usage, "threshold": threshold}
        )


if __name__ == "__main__":
    run()
```

This requires no change to `notification.py`.

## Future Listener Plugins

`notification.py` exposes lightweight hook registration:

```python
from monitoring.notification import register_pre_notification_hook

def audit_hook(context):
    print(context["event"])

register_pre_notification_hook(audit_hook)
```

This prepares the architecture for listener plugins without implementing a
plugin manager yet.

## Future FastAPI Actions

The current layout leaves room for future modules such as:

- `actions.py` for `execute_fastapi_action()`
- `plugins.py` for `execute_plugin()`

These can reuse `config.py`, `scheduler.py`, logging conventions, and event
metadata without changing the existing `send_notification()` API.

Recommended future layout:

```text
monitoring/
  actions.py      # future execute_fastapi_action()
  plugins.py      # future execute_plugin()
```

## Adding a New Monitoring Event

1. Add a section to `notification.ini`:

```ini
[service_unbound]
enabled=true
immediate=true
cron=*/5 * * * *
```

2. Call from a monitor:

```python
send_notification(
    event_type="service_unbound",
    title="Service Down",
    message="Unbound DNS Resolver is not running.",
    severity="critical",
    metadata={"service": "unbound"}
)
```

No framework code changes are required.

## Adding a New Notification Destination

Change only:

```ini
[notification]
url=https://notify.company.local/mytopic
```

No Python source change is required.
