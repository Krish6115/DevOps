from libs.a_00_includes_config import load_config
from libs.a_00_includes_functions import build_context
from libs import (
    a_01_initialBootstrap,
    a_02_basicSettings,
    a_03_installPackages,
    a_04_groupsUserManager,
    a_05_gatewayGroups,
    a_06_gatewayMonitorIPs,
    a_09_dhcpServer,
    a_10_dhcpMappings,
    a_07_dnsResolver,
    a_08_dnsOverrides,
    a_11_freeRadius,
    a_12_freeRadiusMAC,
    a_13_freeRadiusUsers,
    a_17_opnsenseBlocklists,
    a_20_captivePortalZone,
    a_14_watchdog,
    a_15_DynDNS,
    a_16_WOL,
    a_18_limiters,
    a_19_fwAliasesRulesNAT,
    a_21_captivePortalMAC,
    a_22_captivePortalIP,
    a_23_captivePortalSettings,
    a_24_dashboardSettings,
    a_25_installPowerRestore,
)


MODULES = [
    a_01_initialBootstrap,
    a_02_basicSettings,
    a_03_installPackages,
    a_04_groupsUserManager,
    a_05_gatewayGroups,
    a_06_gatewayMonitorIPs,
    a_09_dhcpServer,
    a_10_dhcpMappings,
    a_07_dnsResolver,
    a_08_dnsOverrides,
    a_11_freeRadius,
    a_12_freeRadiusMAC,
    a_13_freeRadiusUsers,
    a_17_opnsenseBlocklists,
    a_20_captivePortalZone,
    a_14_watchdog,
    a_15_DynDNS,
    a_16_WOL,
    a_18_limiters,
    a_19_fwAliasesRulesNAT,
    a_21_captivePortalMAC,
    a_22_captivePortalIP,
    a_23_captivePortalSettings,
    a_24_dashboardSettings,
    a_25_installPowerRestore,
]


from libs.opnsense_backup import preflight_backup_check, BackupError


def _mode(config):
    if config.dry_run or config.api.read_only:
        return "DRY_RUN/READ_ONLY"
    return "CONTROLLED_WRITE"


def run_preflight(config, context, require_backup=False) -> bool:
    """
    Executes mandatory preflight sequence:
      1. Verify safety state.
      2. If in controlled write mode (or require_backup=True), create and verify OPNsense backup.
      3. Fails closed: refuses to proceed if backup acquisition or integrity verification fails.
    """
    mode = _mode(config)
    context.logger.info("composite_preflight_start mode=%s dry_run=%s read_only=%s", mode, config.dry_run, config.api.read_only)

    if mode == "CONTROLLED_WRITE" or require_backup:
        context.logger.info("composite_preflight_backup_required executing_native_backup")
        try:
            backup_result = preflight_backup_check(config, context)
            context.logger.info(
                "composite_preflight_backup_verified xml_path=%s sha256=%s",
                backup_result["xml_path"],
                backup_result["sha256"][:16] + "...",
            )
            return True
        except BackupError as exc:
            context.logger.error("composite_preflight_backup_failed aborting_composite error=%s", exc)
            raise
        except Exception as exc:
            context.logger.error("composite_preflight_unexpected_error aborting_composite error=%s", exc)
            raise BackupError(f"Preflight backup encountered unexpected failure: {exc}")
    else:
        context.logger.info("composite_preflight_safe_mode_confirmed no_writes_permitted")
        return True


def main(config_path="config.ini", require_preflight_backup=False):
    config = load_config(config_path)
    context = build_context(config, "opnsense.composite")

    # PRE-FLIGHT & BACKUP INTEGRITY VERIFICATION
    run_preflight(config, context, require_backup=require_preflight_backup)

    results = []
    for module in MODULES:
        result = module.run(config_path=config_path, context=context)
        results.append(result)
        context.logger.info("composite_module module=%s mode=%s status=%s changed=%s message=%s", result.module, _mode(config), result.status, result.changed, result.message)
        if result.status in ("FAIL", "BLOCKED"):
            context.logger.error("composite_stop module=%s status=%s message=%s", result.module, result.status, result.message)
            break

    # POST-RUN VERIFICATION
    failed_modules = [r.module for r in results if r.status in ("FAIL", "BLOCKED")]
    changed_modules = [r.module for r in results if r.changed]
    context.logger.info(
        "composite_complete total=%s failed=%s changed=%s",
        len(results),
        len(failed_modules),
        len(changed_modules),
    )

    return results


if __name__ == "__main__":
    for item in main():
        print(item)

