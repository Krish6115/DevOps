import configparser
import os


DEFAULT_CONFIG_FILE = os.path.join(os.path.dirname(__file__), "wol_deployment.ini")


def _as_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "yes", "true", "on")


def _as_int(value, default):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


class WOLDeploymentConfig:
    def __init__(self, config_file=DEFAULT_CONFIG_FILE):
        self.config_file = config_file
        self.parser = configparser.RawConfigParser()
        self.parser.optionxform = str
        self.loaded_files = self.parser.read(config_file)

    def loaded(self):
        return len(self.loaded_files) > 0

    def value(self, section, name, default=None):
        if self.parser.has_section(section):
            return self.parser.get(section, name, fallback=default)
        return default

    def deployment_root(self):
        return self.value("deployment", "deployment_root", "/usr/local/wol")

    def startup_directory(self):
        return self.value("deployment", "startup_directory", "/usr/local/etc/rc.d")

    def service_name(self):
        return self.value("deployment", "service_name", "wol_deployment")

    def server_script_name(self):
        return self.value("deployment", "server_script_name", "server.sh")

    def server_service_name(self):
        return self.value("deployment", "server_service_name", "server.service")

    def client_script_name(self):
        return self.value("deployment", "client_script_name", "client.sh")

    def client_service_name(self):
        return self.value("deployment", "client_service_name", "client.service")

    def marker_name(self):
        return self.value("deployment", "marker_name", ".wol_installed")

    def dummy_directory(self):
        path = self.value("deployment", "dummy_directory", "monitoring/wol/dummy")
        if os.path.isabs(path):
            return path
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        return os.path.join(project_root, path)

    def dry_run(self):
        return _as_bool(self.value("deployment", "dry_run", "true"), True)

    def log_directory(self):
        return self.value("deployment", "log_directory", "/var/log/wol")

    def log_file(self):
        log_file = self.value("deployment", "log_file", "monitoring/wol_deployment.log")
        if os.path.isabs(log_file):
            return log_file
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        return os.path.join(project_root, log_file)

    def log_max_bytes(self):
        return _as_int(self.value("deployment", "log_max_bytes", "1048576"), 1048576)

    def log_backup_count(self):
        return _as_int(self.value("deployment", "log_backup_count", "5"), 5)

    def server_script_directory(self):
        return self.value("server_mode", "script_directory", "/usr/local/wol/server")

    def server_schedule_name(self):
        return self.value("server_mode", "schedule_name", "wol_server")

    def server_schedule(self):
        return self.value("server_mode", "schedule", "*/5 * * * *")

    def client_script_directory(self):
        return self.value("client_mode", "script_directory", "wol_client")

    def client_startup_name(self):
        return self.value("client_mode", "startup_name", "wol_client")

    def client_startup_enabled(self):
        return _as_bool(self.value("client_mode", "startup_enabled", "true"), True)


def load_config(config_file=DEFAULT_CONFIG_FILE):
    return WOLDeploymentConfig(config_file)
