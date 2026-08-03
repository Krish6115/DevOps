import json
import logging
import logging.handlers
import os
import shutil
import subprocess
import threading
import time
from datetime import datetime
from subprocess import list2cmdline
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

try:
    from monitoring.config import load_config, reload_config
except ImportError:
    from config import load_config, reload_config


pre_notification_hooks = []
post_notification_hooks = []
_hook_lock = threading.RLock()
_logger_lock = threading.RLock()
_logger_cache = {}


def _timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _ensure_log_dir(log_file):
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)


def _get_logger(config):
    log_file = config.log_file()
    with _logger_lock:
        logger = _logger_cache.get(log_file)
        if logger:
            return logger
        _ensure_log_dir(log_file)
        logger = logging.getLogger("monitoring.notification.{0}".format(abs(hash(log_file))))
        logger.setLevel(getattr(logging, config.log_level(), logging.INFO))
        logger.propagate = False
        handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=config.log_max_bytes(),
            backupCount=config.log_backup_count(),
            encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        _logger_cache[log_file] = logger
        return logger


def _log(config, record):
    try:
        record["timestamp"] = record.get("timestamp", _timestamp())
        _get_logger(config).info(json.dumps(record, sort_keys=True))
    except Exception:
        pass


def register_pre_notification_hook(hook):
    if callable(hook):
        with _hook_lock:
            pre_notification_hooks.append(hook)


def register_post_notification_hook(hook):
    if callable(hook):
        with _hook_lock:
            post_notification_hooks.append(hook)


def _run_hooks(hooks, context):
    with _hook_lock:
        hooks_snapshot = list(hooks)
    for hook in hooks_snapshot:
        try:
            hook(context)
        except Exception as exc:
            context.setdefault("hook_errors", []).append(repr(exc))


def _valid_url(url):
    parsed = urlparse(url)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _truncate_message(message, max_length):
    text = "" if message is None else str(message)
    if max_length and len(text) > max_length:
        return text[:max_length] + "...[truncated]"
    return text


def build_payload(
    event_type,
    title,
    message,
    severity="info",
    metadata=None,
    max_message_length=None,
    schema_version=1,
    message_format="plain"
):
    return {
        "schema_version": schema_version,
        "event_type": event_type,
        "title": title,
        "message": _truncate_message(message, max_message_length),
        "message_format": message_format,
        "severity": severity,
        "metadata": metadata or {},
        "timestamp": _timestamp()
    }


def build_curl_command(url, payload, headers=None, timeout=15, verify_ssl=True):
    command = [
        "curl",
        "-sS",
        "-o", "-",
        "-w", "\n%{http_code}",
        "--max-time", str(timeout),
        "-X", "POST",
        "-H", "Content-Type: application/json",
    ]
    if not verify_ssl:
        command.append("-k")
    for name, value in (headers or {}).items():
        command.extend(["-H", "{0}: {1}".format(name, value)])
    command.extend(["--data", json.dumps(payload), url])
    return command


def parse_curl_output(stdout, stderr=""):
    output = str(stdout or "").strip()
    if "\n" in output:
        response, http_status = output.rsplit("\n", 1)
    else:
        response, http_status = output, ""
    if stderr:
        response = (response + " " + str(stderr).strip()).strip()
    return http_status, response


def _run_curl(command, timeout):
    completed = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout + 5,
        universal_newlines=True
    )
    http_status, response = parse_curl_output(completed.stdout, completed.stderr)
    return completed.returncode, http_status, response


def _merge_headers(base_headers, extra_headers):
    merged = dict(base_headers or {})
    for name, value in (extra_headers or {}).items():
        if "\r" in str(value) or "\n" in str(value):
            continue
        merged[str(name)] = str(value)
    return merged


def _redacted_headers(headers, redacted_names):
    redacted = {}
    for name, value in (headers or {}).items():
        if str(name).strip().lower() in redacted_names:
            redacted[name] = "REDACTED"
        else:
            redacted[name] = value
    return redacted


def _redact_url(url):
    parsed = urlparse(url)
    netloc = parsed.netloc
    if parsed.password:
        netloc = netloc.replace(parsed.password, "REDACTED")
    secret_keys = ("token", "key", "secret", "password", "auth")
    query = []
    for name, value in parse_qsl(parsed.query, keep_blank_values=True):
        if any(secret in name.lower() for secret in secret_keys):
            query.append((name, "REDACTED"))
        else:
            query.append((name, value))
    return urlunparse((parsed.scheme, netloc, parsed.path, parsed.params, urlencode(query), parsed.fragment))


def send_notification(
    event_type,
    title,
    message,
    severity="info",
    metadata=None,
    config_file=None,
    destination_url=None,
    headers=None,
    message_format=None
):
    config = load_config(config_file) if config_file else load_config()
    url = destination_url or config.url()
    severity = severity or config.default_severity()
    message_format = message_format or config.message_format()
    safe_url = _redact_url(url)

    if not config.is_enabled() or not config.event_enabled(event_type):
        _log(config, {
            "event": event_type,
            "severity": severity,
            "destination_url": safe_url,
            "success": True,
            "skipped": True,
            "http_status": "disabled",
            "response": "notification disabled"
        })
        return {
            "success": True,
            "skipped": True,
            "status": "disabled",
            "response": "notification disabled"
        }

    if not config.loaded():
        _log(config, {
            "event": event_type,
            "severity": severity,
            "destination_url": safe_url,
            "success": False,
            "http_status": "config_error",
            "response": "notification config file could not be loaded"
        })
        return {
            "success": False,
            "skipped": False,
            "status": "config_error",
            "response": "notification config file could not be loaded"
        }

    if not url:
        _log(config, {
            "event": event_type,
            "severity": severity,
            "destination_url": safe_url,
            "success": False,
            "http_status": "config_error",
            "response": "notification url is empty"
        })
        return {
            "success": False,
            "skipped": False,
            "status": "config_error",
            "response": "notification url is empty"
        }

    if not _valid_url(url):
        _log(config, {
            "event": event_type,
            "severity": severity,
            "destination_url": safe_url,
            "success": False,
            "http_status": "config_error",
            "response": "notification url is invalid"
        })
        return {
            "success": False,
            "skipped": False,
            "status": "config_error",
            "response": "notification url is invalid"
        }

    if not shutil.which("curl"):
        _log(config, {
            "event": event_type,
            "severity": severity,
            "destination_url": safe_url,
            "success": False,
            "http_status": "curl_missing",
            "response": "curl executable was not found in PATH"
        })
        return {
            "success": False,
            "skipped": False,
            "status": "curl_missing",
            "response": "curl executable was not found in PATH"
        }

    payload = build_payload(
        event_type,
        title,
        message,
        severity,
        metadata,
        config.max_message_length(),
        config.schema_version(),
        message_format
    )
    request_headers = _merge_headers(config.headers(), headers)
    command = build_curl_command(url, payload, request_headers, config.timeout(), config.verify_ssl())
    safe_headers = _redacted_headers(request_headers, config.redact_headers())
    safe_command = build_curl_command(safe_url, payload, safe_headers, config.timeout(), config.verify_ssl())
    command_text = list2cmdline(safe_command)
    context = {
        "event": event_type,
        "severity": severity,
        "destination_url": safe_url,
        "payload": payload,
        "curl_command": command_text
    }
    _run_hooks(pre_notification_hooks, context)

    attempts = config.event_retry_count(event_type) + 1
    last_result = None

    for attempt in range(1, attempts + 1):
        try:
            returncode, http_status, response = _run_curl(command, config.timeout())
            success = returncode == 0 and http_status.startswith("2")
            record = {
                "event": event_type,
                "severity": severity,
                "destination_url": safe_url,
                "curl_command": command_text,
                "exit_code": returncode,
                "http_status": http_status,
                "retry_number": attempt,
                "response": response,
                "success": success,
                "hook_errors": context.get("hook_errors", [])
            }
            _log(config, record)
            last_result = {
                "success": success,
                "skipped": False,
                "status": http_status,
                "response": response,
                "exit_code": returncode,
                "attempt": attempt
            }
            _run_hooks(post_notification_hooks, dict(context, result=last_result))
            if success:
                return last_result
        except subprocess.TimeoutExpired as exc:
            response = "curl timeout: {0}".format(repr(exc))
            _log(config, {
                "event": event_type,
                "severity": severity,
                "destination_url": safe_url,
                "curl_command": command_text,
                "exit_code": "timeout",
                "http_status": "timeout",
                "retry_number": attempt,
                "response": response,
                "success": False,
                "hook_errors": context.get("hook_errors", [])
            })
            last_result = {
                "success": False,
                "skipped": False,
                "status": "timeout",
                "response": response,
                "exit_code": "timeout",
                "attempt": attempt
            }
        except Exception as exc:
            _log(config, {
                "event": event_type,
                "severity": severity,
                "destination_url": safe_url,
                "curl_command": command_text,
                "exit_code": "exception",
                "http_status": "exception",
                "retry_number": attempt,
                "response": repr(exc),
                "success": False,
                "hook_errors": context.get("hook_errors", [])
            })
            last_result = {
                "success": False,
                "skipped": False,
                "status": "exception",
                "response": repr(exc),
                "exit_code": "exception",
                "attempt": attempt
            }
        if attempt < attempts:
            time.sleep(config.event_retry_delay(event_type))

    return last_result


def notify_if_immediate(
    event_type,
    title,
    message,
    severity="info",
    metadata=None,
    config_file=None,
    destination_url=None,
    headers=None,
    message_format=None
):
    config = load_config(config_file) if config_file else load_config()
    if config.event_immediate(event_type):
        return send_notification(
            event_type,
            title,
            message,
            severity,
            metadata,
            config_file,
            destination_url,
            headers,
            message_format
        )
    return {
        "success": True,
        "skipped": True,
        "status": "not_immediate",
        "response": "event is not configured for immediate notification"
    }
