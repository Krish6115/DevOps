import importlib.util
import json
import logging
import logging.handlers
import os
import time

try:
    from monitoring.config import load_config
    from monitoring.listener.plugin_base import ModulePluginAdapter, PluginBase
except ImportError:
    from config import load_config
    from plugin_base import ModulePluginAdapter, PluginBase


def _as_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "yes", "true", "on")


def _as_int(value, default):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def _project_path(path):
    if os.path.isabs(path):
        return path
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    return os.path.join(project_root, path)


class PluginManager:
    def __init__(self, config_file=None):
        self.config = load_config(config_file) if config_file else load_config()
        self.listener_config = self.config.event_config("listener")
        self.plugins = []
        self.plugin_names = set()
        self.logger = self._build_logger()

    def enabled(self):
        return _as_bool(self.listener_config.get("enabled", "true"), True)

    def continue_on_error(self):
        return _as_bool(self.listener_config.get("continue_on_error", "true"), True)

    def execution_timeout(self):
        return _as_int(self.listener_config.get("execution_timeout", "60"), 60)

    def plugin_directory(self):
        return _project_path(self.listener_config.get("plugin_directory", "monitoring/plugins"))

    def _build_logger(self):
        log_file = _project_path(self.listener_config.get("listener_log_file", "monitoring/listener.log"))
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        logger = logging.getLogger("monitoring.listener.{0}".format(abs(hash(log_file))))
        logger.setLevel(logging.INFO)
        logger.propagate = False
        if not logger.handlers:
            handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=_as_int(self.listener_config.get("listener_log_max_bytes", "1048576"), 1048576),
                backupCount=_as_int(self.listener_config.get("listener_log_backup_count", "5"), 5),
                encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
        return logger

    def log(self, record):
        try:
            self.logger.info(json.dumps(record, sort_keys=True))
        except Exception:
            pass

    def discover_plugins(self):
        self.plugins = []
        self.plugin_names = set()
        plugin_dir = self.plugin_directory()
        if not os.path.isdir(plugin_dir):
            self.log({
                "action": "plugin_directory_missing",
                "plugin_directory": plugin_dir
            })
            return self.plugins

        for filename in sorted(os.listdir(plugin_dir)):
            if not filename.endswith(".py"):
                continue
            if filename == "__init__.py" or filename.startswith("."):
                continue
            path = os.path.join(plugin_dir, filename)
            if os.path.isdir(path) or "__pycache__" in path:
                continue
            self._load_plugin_file(path)
        return self.plugins

    def _load_plugin_file(self, path):
        module_name = "monitoring_plugin_{0}".format(os.path.splitext(os.path.basename(path))[0])
        try:
            spec = importlib.util.spec_from_file_location(module_name, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            plugin = self._plugin_from_module(module)
            plugin.validate()
            if plugin.PLUGIN_NAME in self.plugin_names:
                self.log({
                    "action": "plugin_skipped",
                    "plugin": plugin.PLUGIN_NAME,
                    "path": path,
                    "error": "duplicate plugin name"
                })
                return
            self.plugin_names.add(plugin.PLUGIN_NAME)
            self.plugins.append(plugin)
            self.log({
                "action": "plugin_loaded",
                "plugin": plugin.PLUGIN_NAME,
                "supported_events": list(plugin.SUPPORTED_EVENTS),
                "path": path
            })
        except Exception as exc:
            self.log({
                "action": "plugin_skipped",
                "path": path,
                "error": repr(exc)
            })

    def _plugin_from_module(self, module):
        plugin_class = getattr(module, "PLUGIN_CLASS", None)
        if plugin_class:
            plugin = plugin_class()
            if not isinstance(plugin, PluginBase):
                raise ValueError("PLUGIN_CLASS must inherit PluginBase")
            return plugin
        return ModulePluginAdapter(module)

    def plugins_for_event(self, event_type):
        if not self.plugins:
            self.discover_plugins()
        return [plugin for plugin in self.plugins if plugin.supports(event_type)]

    def execute_plugins(self, context):
        results = []
        if not self.enabled():
            self.log({
                "action": "listener_disabled",
                "event_type": context.event_type
            })
            return results

        for plugin in self.plugins_for_event(context.event_type):
            started = time.time()
            record = {
                "action": "plugin_execution",
                "plugin": plugin.PLUGIN_NAME,
                "event_type": context.event_type,
                "context": context.to_dict()
            }
            self.log(record)
            try:
                result = plugin.execute(context)
                elapsed = round(time.time() - started, 3)
                timeout_exceeded = elapsed > self.execution_timeout()
                self.log({
                    "action": "plugin_success",
                    "plugin": plugin.PLUGIN_NAME,
                    "event_type": context.event_type,
                    "execution_time": elapsed,
                    "timeout_exceeded": timeout_exceeded,
                    "result": result
                })
                results.append({
                    "plugin": plugin.PLUGIN_NAME,
                    "success": True,
                    "execution_time": elapsed,
                    "timeout_exceeded": timeout_exceeded,
                    "result": result
                })
            except Exception as exc:
                elapsed = round(time.time() - started, 3)
                self.log({
                    "action": "plugin_failure",
                    "plugin": plugin.PLUGIN_NAME,
                    "event_type": context.event_type,
                    "execution_time": elapsed,
                    "error": repr(exc)
                })
                results.append({
                    "plugin": plugin.PLUGIN_NAME,
                    "success": False,
                    "execution_time": elapsed,
                    "error": repr(exc)
                })
                if not self.continue_on_error():
                    break
        return results
