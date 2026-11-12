import base64
import json
import http.client
import logging
import ssl
import time
from dataclasses import dataclass, field
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from urllib import error, request


class ApiError(RuntimeError):
    pass


class VerificationError(RuntimeError):
    pass


class ReadOnlyModeError(ApiError):
    pass


@dataclass
class ModuleResult:
    module: str
    status: str
    changed: bool = False
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RunContext:
    config: Any
    api_client: Optional[Any] = None
    selenium_driver: Optional[Any] = None
    logger: Optional[logging.Logger] = None
    dry_run: bool = True
    discovered_state: Dict[str, Any] = field(default_factory=dict)
    created_objects: Dict[str, Any] = field(default_factory=dict)
    object_ids: Dict[str, Any] = field(default_factory=dict)
    validation_results: Dict[str, Any] = field(default_factory=dict)


SENSITIVE_KEYS = ("password", "secret", "token", "key", "apikey", "api_key", "authorization")
_LOG_HANDLERS = {}


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        clean = {}
        for key, item in value.items():
            if any(marker in str(key).lower() for marker in SENSITIVE_KEYS):
                clean[key] = "<redacted>"
            else:
                clean[key] = redact(item)
        return clean
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def setup_logger(name: str, config) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(getattr(logging, config.log_level, logging.INFO))
    logger.propagate = False
    log_path = Path(config.log_file)
    if not log_path.is_absolute():
        log_path = config.path.parent / log_path
    log_path = log_path.resolve()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    cache_key = str(log_path).lower()
    if cache_key not in _LOG_HANDLERS:
        handler = RotatingFileHandler(str(log_path), maxBytes=config.log_max_bytes, backupCount=config.log_backup_count)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        _LOG_HANDLERS[cache_key] = handler
    logger.addHandler(_LOG_HANDLERS[cache_key])
    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
    logger.addHandler(console)
    return logger


class OPNsenseApiClient:
    def __init__(self, base_url: str, key: str, secret: str, verify_ssl: bool = True, timeout: int = 30, logger: Optional[logging.Logger] = None, transport: Optional[Callable] = None, read_only: bool = True):
        self.base_url = base_url.rstrip("/")
        self.key = key
        self.secret = secret
        self.verify_ssl = verify_ssl
        self.timeout = timeout
        self.logger = logger or logging.getLogger("opnsense.api")
        self.transport = transport
        self.read_only = read_only

    def get(self, path: str) -> Dict[str, Any]:
        return self.request("GET", path)

    def post(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self.request("POST", path, payload)

    def put(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self.request("PUT", path, payload)

    def patch(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self.request("PATCH", path, payload)

    def delete(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self.request("DELETE", path, payload)

    def request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        method = method.upper()
        if self.read_only and method != "GET":
            raise ReadOnlyModeError("Read-only mode blocks " + method + " request to " + path)
        if not path.startswith("/"):
            path = "/" + path
        start = time.time()
        if self.transport is not None:
            response = self.transport(method, path, payload or {})
            self.logger.info("api_request method=%s path=%s status=mock elapsed_ms=%s", method, path, int((time.time() - start) * 1000))
            return response
        body = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        auth = base64.b64encode((self.key + ":" + self.secret).encode("utf-8")).decode("ascii")
        headers["Authorization"] = "Basic " + auth
        req = request.Request(self.base_url + path, data=body, headers=headers, method=method)
        context = None if self.verify_ssl else ssl._create_unverified_context()
        try:
            with request.urlopen(req, timeout=self.timeout, context=context) as response:
                try:
                    raw_bytes = response.read()
                except http.client.IncompleteRead as exc:
                    raw_bytes = exc.partial
                    self.logger.warning("api_incomplete_read method=%s path=%s bytes=%s", method, path, len(raw_bytes))
                raw = raw_bytes.decode("utf-8")
                self.logger.info("api_request method=%s path=%s status=%s elapsed_ms=%s", method, path, response.status, int((time.time() - start) * 1000))
                if not raw:
                    return {}
                return json.loads(raw)
        except error.HTTPError as exc:
            response_body = exc.read().decode("utf-8", errors="replace")
            self.logger.error("api_http_error method=%s path=%s status=%s body=%s", method, path, exc.code, response_body[:500])
            raise ApiError("OPNsense API HTTP error " + str(exc.code) + " for " + path)
        except Exception as exc:
            self.logger.error("api_error method=%s path=%s error=%s", method, path, exc)
            raise ApiError("OPNsense API request failed for " + path + ": " + str(exc))

    def download_bytes(self, path: str) -> bytes:
        if not path.startswith("/"):
            path = "/" + path
        start = time.time()
        if self.transport is not None:
            res = self.transport("GET", path, {})
            if isinstance(res, bytes):
                return res
            if isinstance(res, str):
                return res.encode("utf-8")
            return json.dumps(res).encode("utf-8")
        headers = {"Accept": "application/octet-stream, application/xml, */*"}
        auth = base64.b64encode((self.key + ":" + self.secret).encode("utf-8")).decode("ascii")
        headers["Authorization"] = "Basic " + auth
        req = request.Request(self.base_url + path, headers=headers, method="GET")
        context = None if self.verify_ssl else ssl._create_unverified_context()
        try:
            with request.urlopen(req, timeout=self.timeout, context=context) as response:
                try:
                    raw_bytes = response.read()
                except http.client.IncompleteRead as exc:
                    raw_bytes = exc.partial
                    self.logger.warning("api_incomplete_read method=GET path=%s bytes=%s", path, len(raw_bytes))
                self.logger.info("api_download method=GET path=%s status=%s bytes=%s elapsed_ms=%s", path, response.status, len(raw_bytes), int((time.time() - start) * 1000))
                return raw_bytes
        except error.HTTPError as exc:
            self.logger.error("api_download_http_error method=GET path=%s status=%s", path, exc.code)
            raise ApiError("OPNsense API HTTP error " + str(exc.code) + " for " + path)
        except Exception as exc:
            self.logger.error("api_download_error method=GET path=%s error=%s", path, exc)
            raise ApiError("OPNsense API download failed for " + path + ": " + str(exc))



def build_api_client(config, logger=None, transport=None) -> Optional[OPNsenseApiClient]:
    if not config.api.enabled:
        return None
    return OPNsenseApiClient(
        base_url=config.api.base_url,
        key=config.api.key,
        secret=config.api.secret,
        verify_ssl=config.api.verify_ssl,
        timeout=config.api.timeout,
        logger=logger,
        transport=transport,
        read_only=config.api.read_only,
    )


def build_context(config, logger_name: str = "opnsense", transport=None) -> RunContext:
    logger = setup_logger(logger_name, config)
    api_client = build_api_client(config, logger=logger, transport=transport)
    return RunContext(config=config, api_client=api_client, logger=logger, dry_run=config.dry_run)


def require_api(context: RunContext) -> OPNsenseApiClient:
    if context.api_client is None:
        raise ApiError("OPNsense API is disabled or not configured. Enable [api] after credentials are available.")
    return context.api_client


def recursive_contains_package(data: Any, package_name: str) -> Optional[bool]:
    target = package_name.lower()
    if isinstance(data, dict):
        lower_keys = {str(key).lower(): value for key, value in data.items()}
        text_values = " ".join(str(value).lower() for value in data.values() if not isinstance(value, (dict, list)))
        if target in text_values or str(data.get("name", "")).lower() == target or str(data.get("pkg", "")).lower() == target:
            for flag in ("installed", "configured", "active"):
                if flag in lower_keys:
                    return bool(lower_keys[flag])
            return True
        for value in data.values():
            found = recursive_contains_package(value, package_name)
            if found is not None:
                return found
    elif isinstance(data, list):
        for item in data:
            found = recursive_contains_package(item, package_name)
            if found is not None:
                return found
    return None


def verified_endpoint_note(path: str) -> str:
    return "Documented OPNsense endpoint used: " + path







