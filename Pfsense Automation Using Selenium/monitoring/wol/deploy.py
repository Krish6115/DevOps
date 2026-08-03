import json
import logging
import logging.handlers
import os
import time

try:
    from monitoring.wol.configuration import load_config
    from monitoring.wol.installer import CLIENT_MODE, INSTALLED, NOT_INSTALLED, default_mode_for_platform, install, is_installed, uninstall, verify_installation
    from monitoring.wol.platform_detector import detect_platform
except ImportError:
    from configuration import load_config
    from installer import CLIENT_MODE, INSTALLED, NOT_INSTALLED, default_mode_for_platform, install, is_installed, uninstall, verify_installation
    from platform_detector import detect_platform


def _build_logger(config):
    log_file = config.log_file()
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    logger = logging.getLogger("monitoring.wol.{0}".format(abs(hash(log_file))))
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=config.log_max_bytes(),
            backupCount=config.log_backup_count(),
            encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    return logger


def _log(logger, record):
    try:
        logger.info(json.dumps(record, sort_keys=True))
    except Exception:
        pass


def select_action(installation_state):
    if installation_state == INSTALLED:
        return "uninstall"
    if installation_state == NOT_INSTALLED:
        return "install"
    return "verify"


def deploy(connection=None, config_file=None, mode=None, action=None, dry_run=None):
    started = time.time()
    config = load_config(config_file) if config_file else load_config()
    if dry_run is None:
        dry_run = config.dry_run()
    logger = _build_logger(config)
    platform_result = detect_platform(connection)
    platform = platform_result.get("platform")
    selected_mode = mode or default_mode_for_platform(platform)
    installation_state = is_installed(config, connection, selected_mode)
    selected_action = action or select_action(installation_state)
    result = {
        "platform": platform,
        "platform_detection": platform_result,
        "installation_state": installation_state,
        "selected_mode": selected_mode,
        "selected_action": selected_action,
        "dry_run": dry_run,
        "success": False,
        "errors": []
    }

    _log(logger, {
        "event": "deployment_start",
        "platform": platform,
        "installation_state": installation_state,
        "selected_mode": selected_mode,
        "selected_action": selected_action,
        "dry_run": dry_run
    })

    try:
        if selected_action == "install":
            action_result = install(config, connection, selected_mode, dry_run)
        elif selected_action == "uninstall":
            action_result = uninstall(config, connection, selected_mode, dry_run)
        elif selected_action == "verify":
            action_result = verify_installation(config, connection, selected_mode)
        else:
            action_result = {"success": False, "error": "unknown action: {0}".format(selected_action)}
        result["action_result"] = action_result
        result["verification"] = verify_installation(config, connection, selected_mode)
        result["success"] = bool(action_result.get("success"))
    except Exception as exc:
        result["errors"].append(repr(exc))

    result["execution_time"] = round(time.time() - started, 3)
    _log(logger, {
        "event": "deployment_complete",
        "result": result
    })
    return result


if __name__ == "__main__":
    print(json.dumps(deploy(dry_run=True), indent=2, sort_keys=True))
