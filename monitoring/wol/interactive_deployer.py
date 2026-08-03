import json

try:
    from monitoring.wol.deploy import deploy
    from monitoring.wol.installer import CLIENT_MODE, SERVER_MODE, LocalConnection
    from monitoring.wol.platform_detector import LINUX, PFSENSE, WINDOWS, UNKNOWN, normalize_platform
except ImportError:
    from deploy import deploy
    from installer import CLIENT_MODE, SERVER_MODE, LocalConnection
    from platform_detector import LINUX, PFSENSE, WINDOWS, UNKNOWN, normalize_platform


class InteractiveConnection(LocalConnection):
    def __init__(self, platform_hint=None):
        self.platform_hint = platform_hint or ""

    def run(self, command):
        return self.platform_hint


def _prompt(message, default=""):
    value = input("{0}{1}: ".format(message, " [{0}]".format(default) if default else "")).strip()
    if not value:
        return default
    return value


def _yes_no(message, default=True):
    default_text = "Y/n" if default else "y/N"
    value = input("{0} [{1}]: ".format(message, default_text)).strip().lower()
    if not value:
        return default
    return value in ("y", "yes", "true", "1")


def interactive_deploy(config_file=None):
    print("Wake-on-LAN Interactive Deployer")
    print("--------------------------------")
    target = _prompt("Target/client name or address", "local")
    platform_input = _prompt("Platform hint: pfSense, Linux, Windows, or blank for auto-detect", "")
    platform = normalize_platform(platform_input)
    platform_hint = "" if platform == UNKNOWN else platform
    connection = InteractiveConnection(platform_hint)

    default_mode = SERVER_MODE if platform == PFSENSE else CLIENT_MODE
    mode = _prompt("Deployment mode: server or client", default_mode).lower()
    if mode not in (SERVER_MODE, CLIENT_MODE):
        mode = default_mode

    action = _prompt("Action: install, uninstall, verify, or blank for auto", "")
    if action not in ("install", "uninstall", "verify", ""):
        action = ""
    dry_run = _yes_no("Dry-run only", True)

    result = deploy(
        connection=connection,
        config_file=config_file,
        mode=mode,
        action=action or None,
        dry_run=dry_run
    )
    result["target"] = target
    print(json.dumps(result, indent=2, sort_keys=True))
    return result


if __name__ == "__main__":
    interactive_deploy()
