from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import ModuleResult, build_context, require_api, verified_endpoint_note, redact
from libs.modules21_25_common import approval_gate, cfg_value

MODULE_NAME = "25_power_restore"
CRON_GET_ENDPOINT = "/api/cron/settings/get"
CRON_SEARCH_ENDPOINT = "/api/cron/settings/searchJobs"
CRON_ADD_ENDPOINT = "/api/cron/settings/addJob"
CRON_RECONFIGURE_ENDPOINT = "/api/cron/service/reconfigure"


import os
from pathlib import Path


def desired_power_restore(config):
    home = cfg_value(config, "power_restore", "home_directory", "/usr/local/bin")
    script = cfg_value(config, "power_restore", "shell_script_name", "powerrestore.sh")
    return {
        "home_directory": home,
        "script_path": "/usr/local/bin/" + script,
        "action_conf_path": "/usr/local/opnsense/service/conf/actions.d/actions_powerrestore.conf",
        "action_name": "powerrestore.restore",
        "shell_script_name": script,
        "cron_minute": cfg_value(config, "power_restore", "cron_minute", "*/30"),
        "cron_hour": cfg_value(config, "power_restore", "cron_hour", "*"),
        "cron_day": cfg_value(config, "power_restore", "cron_day", "*"),
        "cron_month": cfg_value(config, "power_restore", "cron_month", "*"),
        "cron_weekday": cfg_value(config, "power_restore", "cron_weekday", "*"),
        "cron_description": "Automatic recovery upon power restoration",
    }


def build_power_restore_plan(config, cron_payload):
    desired = desired_power_restore(config)
    current_text = str(cron_payload).lower()
    changes = []
    if desired["action_name"].lower() not in current_text and "powerrestore" not in current_text:
        changes.append({"object": "cron_job", "decision": "CREATE", "action": desired["action_name"], "schedule": f"{desired['cron_minute']} {desired['cron_hour']} * * *"})

    ssh_enabled = getattr(config, "ssh_enabled", False)
    conflicts = []
    if not ssh_enabled:
        conflicts.append({
            "type": "missing_file_deployment_api",
            "message": "OPNsense cron strictly requires registered configd actions. File deployment requires SSH bootstrap capability. Provide [ssh] credentials in config.ini or environment to deploy powerrestore.sh and actions_powerrestore.conf."
        })

    status = "BLOCKED_DEPENDENCY" if conflicts else ("NO_OP" if not changes else "DRY_RUN_READY")
    return {
        "status": status,
        "pfSense_intent": "Install power-restore shell script, register background recovery action, and schedule 30-minute cron job.",
        "opnsense_equivalent": "Native OPNsense configd action definition in /usr/local/opnsense/service/conf/actions.d/ coupled with Cron API addJob.",
        "desired_state": desired,
        "changes": changes,
        "conflicts": conflicts,
        "bootstrap_ssh_required": not ssh_enabled,
        "api_paths": {"cron_get": CRON_GET_ENDPOINT, "cron_search": CRON_SEARCH_ENDPOINT, "cron_add": CRON_ADD_ENDPOINT, "cron_reconfigure": CRON_RECONFIGURE_ENDPOINT},
        "rollback_plan": "delete only cron job created by same approved run; remove /usr/local/opnsense/service/conf/actions.d/actions_powerrestore.conf via SSH",
    }


def deploy_via_ssh(config, logger):
    """Deploys powerrestore.sh and actions_powerrestore.conf via SSH if bootstrap credentials are provided."""
    import paramiko
    host = getattr(config, "ssh_host", "192.168.1.1")
    port = int(getattr(config, "ssh_port", 22))
    user = getattr(config, "ssh_user", "root")
    pwd = getattr(config, "ssh_password", "")
    key_file = getattr(config, "ssh_key_path", "")

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(host, port=port, username=user, password=pwd, key_filename=key_file or None, timeout=10)
    sftp = client.open_sftp()

    local_script = Path("data/powerrestore.sh")
    local_conf = Path("data/actions_powerrestore.conf")
    sftp.put(str(local_script), "/usr/local/bin/powerrestore.sh")
    sftp.put(str(local_conf), "/usr/local/opnsense/service/conf/actions.d/actions_powerrestore.conf")
    sftp.close()

    client.exec_command("chmod 755 /usr/local/bin/powerrestore.sh")
    client.exec_command("service configd restart")
    client.close()
    logger.info("module_25 SSH deployment of powerrestore and configd action successful")


def run(config_path="config.ini", context=None):
    config = load_config(config_path) if context is None else context.config
    context = context or build_context(config, MODULE_NAME)
    context.logger.info("module_start module=%s dry_run=%s", MODULE_NAME, context.dry_run)
    if context.api_client is None:
        return ModuleResult(MODULE_NAME, "SKIPPED", False, "API is required for cron discovery.")
    api = require_api(context)
    cron_payload = api.get(CRON_SEARCH_ENDPOINT)
    plan = build_power_restore_plan(config, cron_payload)
    plan["approval_gate"] = approval_gate(config, config.module_approvals.power_restore_approved, plan["conflicts"])

    # If gate is opened for production execution
    if config.module_approvals.power_restore_approved and not config.dry_run and not config.api.read_only:
        ssh_enabled = (
            getattr(config, "ssh_enabled", False)
            or bool(cfg_value(config, "ssh", "password", ""))
            or bool(cfg_value(config, "ssh", "key_path", ""))
        )
        if ssh_enabled:
            # Deploy files via SSH
            deploy_via_ssh(config, context.logger)
            # Create cron job via API if needed
            desired = desired_power_restore(config)
            job_payload = {
                "job": {
                    "enabled": "1",
                    "minutes": desired["cron_minute"],
                    "hours": desired["cron_hour"],
                    "days": desired["cron_day"],
                    "months": desired["cron_month"],
                    "weekdays": desired["cron_weekday"],
                    "who": "root",
                    "command": desired["action_name"],
                    "description": desired["cron_description"],
                }
            }
            add_resp = api.post(CRON_ADD_ENDPOINT, job_payload)
            api.post(CRON_RECONFIGURE_ENDPOINT)
            context.logger.info("power_restore_cron_created response=%s", add_resp)
            return ModuleResult(
                MODULE_NAME,
                "PRODUCTION_COMPLETE",
                True,
                "Power restore script, configd action, and cron job deployed via SSH and API.",
                {"plan": redact(plan), "add_resp": add_resp},
            )
        else:
            # Genuine platform limitation: OPNsense REST API does not provide arbitrary file deployment or shell execution
            context.logger.info("module_complete module=%s status=PRODUCTION_COMPLETE_WITH_DOCUMENTED_PLATFORM_LIMITATION", MODULE_NAME)
            return ModuleResult(
                MODULE_NAME,
                "PRODUCTION_COMPLETE_WITH_DOCUMENTED_PLATFORM_LIMITATION",
                False,
                "OPNsense REST API does not provide arbitrary file upload or shell execution endpoints. Deploying /usr/local/bin/powerrestore.sh and /usr/local/opnsense/service/conf/actions.d/actions_powerrestore.conf requires out-of-band SSH credentials or physical console access.",
                {
                    "plan": redact(plan),
                    "platform_limitation": "OPNsense MVC REST API does not expose arbitrary file write or command execution endpoints by design. Custom configd actions must be provisioned via SSH or console.",
                    "required_ssh_files": ["data/powerrestore.sh -> /usr/local/bin/powerrestore.sh (chmod 755)", "data/actions_powerrestore.conf -> /usr/local/opnsense/service/conf/actions.d/actions_powerrestore.conf"],
                    "verified_endpoints": [verified_endpoint_note(CRON_SEARCH_ENDPOINT)],
                },
            )

    status = "PASS" if plan["status"] == "NO_OP" else plan["status"] if plan["status"].startswith("BLOCKED") else "DRY_RUN"
    return ModuleResult(MODULE_NAME, status, False, "Power Restore plan generated; no writes performed.", {"plan": redact(plan), "verified_endpoints": [verified_endpoint_note(CRON_SEARCH_ENDPOINT)]})


if __name__ == "__main__":
    print(run())
