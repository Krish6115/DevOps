import os
import time

try:
    from monitoring.wol.platform_detector import PFSENSE
except ImportError:
    from platform_detector import PFSENSE


INSTALLED = "INSTALLED"
NOT_INSTALLED = "NOT_INSTALLED"
UNKNOWN = "UNKNOWN"

SERVER_MODE = "server"
CLIENT_MODE = "client"


class LocalConnection:
    def run(self, command):
        return os.popen(command).read()

    def exists(self, path):
        return os.path.exists(path)

    def write_file(self, path, content):
        directory = os.path.dirname(path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
        with open(path, "w", encoding="utf-8") as fp:
            fp.write(content)

    def read_file(self, path):
        with open(path, "r", encoding="utf-8") as fp:
            return fp.read()

    def remove(self, path):
        if os.path.isdir(path):
            for root, dirs, files in os.walk(path, topdown=False):
                for filename in files:
                    os.remove(os.path.join(root, filename))
                for dirname in dirs:
                    os.rmdir(os.path.join(root, dirname))
            os.rmdir(path)
        elif os.path.exists(path):
            os.remove(path)


def default_mode_for_platform(platform):
    if platform == PFSENSE:
        return SERVER_MODE
    return CLIENT_MODE


def _script_path(config, mode):
    if mode == SERVER_MODE:
        return os.path.join(config.server_script_directory(), config.server_script_name())
    return os.path.join(config.client_script_directory(), config.client_script_name())


def _service_path(config, mode):
    if mode == SERVER_MODE:
        return os.path.join(config.startup_directory(), config.server_service_name())
    return os.path.join(config.startup_directory(), config.client_service_name())


def _marker_path(config, mode):
    root = config.server_script_directory() if mode == SERVER_MODE else config.client_script_directory()
    return os.path.join(root, config.marker_name())


def _dummy_path(config, filename):
    return os.path.join(config.dummy_directory(), filename)


def _payload(config, mode):
    if mode == SERVER_MODE:
        return [
            (_dummy_path(config, config.server_script_name()), _script_path(config, mode), "script"),
            (_dummy_path(config, config.server_service_name()), _service_path(config, mode), "service")
        ]
    return [
        (_dummy_path(config, config.client_script_name()), _script_path(config, mode), "script"),
        (_dummy_path(config, config.client_service_name()), _service_path(config, mode), "service")
    ]


def is_installed(config, connection=None, mode=CLIENT_MODE):
    connection = connection or LocalConnection()
    try:
        if connection.exists(_marker_path(config, mode)):
            return INSTALLED
        return NOT_INSTALLED
    except Exception:
        return UNKNOWN


def install(config, connection=None, mode=CLIENT_MODE, dry_run=False):
    connection = connection or LocalConnection()
    files_installed = []
    planned = [
        {"action": "copy_file", "source": source, "path": destination, "kind": kind}
        for source, destination, kind in _payload(config, mode)
    ]
    planned.append({"action": "simulate_enable_service", "service": config.service_name(), "mode": mode})
    planned.append({"action": "write_marker", "path": _marker_path(config, mode)})
    if dry_run:
        return {"success": True, "dry_run": True, "files_installed": [], "service_enabled": False, "marker": _marker_path(config, mode), "planned": planned}
    for source, destination, _kind in _payload(config, mode):
        content = connection.read_file(source)
        connection.write_file(destination, content)
        files_installed.append(destination)
    marker = {
        "installed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "mode": mode,
        "service_name": config.service_name(),
        "files": files_installed
    }
    connection.write_file(_marker_path(config, mode), str(marker))
    return {"success": True, "dry_run": False, "files_installed": files_installed, "service_enabled": True, "marker": _marker_path(config, mode), "planned": planned}


def uninstall(config, connection=None, mode=CLIENT_MODE, dry_run=False):
    connection = connection or LocalConnection()
    paths = [_script_path(config, mode), _service_path(config, mode), _marker_path(config, mode)]
    planned = [{"action": "remove", "path": path} for path in paths]
    planned.insert(0, {"action": "simulate_disable_service", "service": config.service_name(), "mode": mode})
    if dry_run:
        return {"success": True, "dry_run": True, "files_removed": [], "service_disabled": False, "planned": planned}
    removed = []
    for path in paths:
        if connection.exists(path):
            connection.remove(path)
            removed.append(path)
    return {"success": True, "dry_run": False, "files_removed": removed, "service_disabled": True, "planned": planned}


def verify_installation(config, connection=None, mode=CLIENT_MODE):
    state = is_installed(config, connection, mode)
    return {
        "success": state == INSTALLED,
        "state": state,
        "script_path": _script_path(config, mode),
        "service_path": _service_path(config, mode),
        "marker_path": _marker_path(config, mode)
    }
