import configparser
import ipaddress
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


class ConfigError(ValueError):
    pass


def _split_list(value: str) -> List[str]:
    return [item.strip() for item in value.replace("\n", ",").split(",") if item.strip()]


def _bool(value: str, default: bool = False) -> bool:
    if value is None or str(value).strip() == "":
        return default
    value = str(value).strip().lower()
    if value in ("1", "yes", "true", "on", "enabled"):
        return True
    if value in ("0", "no", "false", "off", "disabled"):
        return False
    raise ConfigError("Invalid boolean value: " + str(value))


def _secret(value: str) -> str:
    value = str(value or "").strip()
    if value.startswith("env:"):
        var_name = value[4:]
        resolved = os.environ.get(var_name, "")
        if not resolved and os.name == "nt":
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                    resolved, _ = winreg.QueryValueEx(key, var_name)
            except Exception:
                pass
        return resolved or ""
    return value


def _validate_ip(value: str, field_name: str, allow_dhcp: bool = False, allow_empty: bool = False) -> None:
    value = str(value or "").strip()
    if allow_empty and value == "":
        return
    if allow_dhcp and value.lower() == "dhcp":
        return
    try:
        ipaddress.ip_address(value)
    except ValueError:
        raise ConfigError(field_name + " must be a valid IP address: " + value)


def _validate_subnet_bits(value: str, field_name: str, allow_dhcp: bool = False) -> None:
    value = str(value or "").strip().lower()
    if allow_dhcp and value == "dhcp":
        return
    try:
        bits = int(value)
    except ValueError:
        raise ConfigError(field_name + " must be an integer prefix length")
    if bits < 0 or bits > 128:
        raise ConfigError(field_name + " must be between 0 and 128")


@dataclass(frozen=True)
class ApiConfig:
    enabled: bool
    base_url: str
    key: str
    secret: str
    verify_ssl: bool
    timeout: int
    read_only: bool


@dataclass(frozen=True)
class SeleniumConfig:
    enabled: bool
    firefox_binary: str
    geckodriver: str
    timeout: int
    implicit_wait: int
    headless: bool


@dataclass(frozen=True)
class InterfaceConfig:
    ids: List[str]
    names: List[str]
    ips: List[str]
    subnet_bits: List[str]
    download_speeds: List[str] = field(default_factory=list)
    upload_speeds: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class GatewayConfig:
    names: List[str]
    ips: List[str]
    monitor_ips: List[str]


@dataclass(frozen=True)
class GatewayGroupConfig:
    names: List[str]
    seqs: List[str]


@dataclass(frozen=True)
class GatewayIdentityConfig:
    business_identity: str
    logical_gateway: str
    interface: str
    ipprotocol: str
    dynamic: Optional[bool]
    configured_name: str = ""
    expected_runtime_name: str = ""


@dataclass(frozen=True)
class ModuleApprovalConfig:
    package_install_approved: bool
    user_manager_approved: bool
    gateway_group_approved: bool
    gateway_monitor_approved: bool
    dns_resolver_approved: bool = False
    dns_overrides_approved: bool = False
    dhcp_server_approved: bool = False
    dhcp_mappings_approved: bool = False
    freeradius_base_approved: bool = False
    freeradius_macs_approved: bool = False
    freeradius_users_approved: bool = False
    user_manager_schema_verification_approved: bool = False
    gateway_group_schema_verification_approved: bool = False
    gateway_monitor_schema_verification_approved: bool = False
    watchdog_approved: bool = False
    dyndns_approved: bool = False
    wol_approved: bool = False
    pfblocker_approved: bool = False
    blocklists_approved: bool = False
    limiters_approved: bool = False
    firewall_approved: bool = False
    captive_portal_zone_approved: bool = False
    captive_portal_macs_approved: bool = False
    captive_portal_ips_approved: bool = False
    captive_portal_settings_approved: bool = False
    dashboard_approved: bool = False
    power_restore_approved: bool = False


@dataclass(frozen=True)
class InterfaceAssignmentPlanConfig:
    expected_wan_device: str
    expected_lan_device: str
    secondary_wan_business_role: str
    secondary_wan_logical_interface: str
    secondary_wan_candidate_device: str
    interface_assignment_approved: bool


@dataclass(frozen=True)
class DhcpConfig:
    backend: str
    interface: str
    range_start: str
    range_end: str
    default_lease_time: int
    max_lease_time: int


@dataclass(frozen=True)
class FreeRadiusConfig:
    enabled: bool
    client_name: str
    client_ip: str
    shared_secret: str
    auth_port: int
    acct_port: int
    enable_service: bool
    log_authbadpass: bool
    log_authgoodpass: bool
    vlanassign: bool
    password_encryption: str
    mac_password_source: str


@dataclass(frozen=True)
class PackageCapability:
    name: str
    enabled: bool
    package_name: str
    required_for: str
    verified: bool


@dataclass(frozen=True)
class OPNsenseConfig:
    path: Path
    platform: str
    dry_run: bool
    management_base_url: str
    api: ApiConfig
    selenium: SeleniumConfig
    log_file: str
    log_max_bytes: int
    log_backup_count: int
    log_level: str
    hostname: str
    domain: str
    timezone: str
    ipv6_enabled: bool
    lan_interface_id: str
    lan_ip: str
    lan_subnet_bits: str
    wan: InterfaceConfig
    gateways: GatewayConfig
    gateway_groups: GatewayGroupConfig
    gateway_identities: Dict[str, GatewayIdentityConfig]
    module_approvals: ModuleApprovalConfig
    dns_servers: List[str]
    dhcp: DhcpConfig
    freeradius: FreeRadiusConfig
    interface_assignment_plan: InterfaceAssignmentPlanConfig
    packages: Dict[str, PackageCapability] = field(default_factory=dict)


def _get(parser: configparser.ConfigParser, section: str, option: str, default: str = "") -> str:
    if parser.has_option(section, option):
        return parser.get(section, option).strip()
    return default


def _load_gateway_identities(parser, wan: InterfaceConfig, gateways: GatewayConfig, assignment_plan: InterfaceAssignmentPlanConfig) -> Dict[str, GatewayIdentityConfig]:
    rules = {}
    for section in parser.sections():
        if section.startswith("gateway_identity."):
            business_identity = section.split(".", 1)[1]
            rules[business_identity] = GatewayIdentityConfig(
                business_identity=business_identity,
                logical_gateway=_get(parser, section, "logical_gateway"),
                interface=_get(parser, section, "interface").lower(),
                ipprotocol=_get(parser, section, "ipprotocol", "inet").lower(),
                dynamic=None if _get(parser, section, "dynamic", "") == "" else _bool(_get(parser, section, "dynamic")),
                configured_name=_get(parser, section, "configured_name"),
                expected_runtime_name=_get(parser, section, "expected_runtime_name"),
            )
    if not rules and len(wan.ids) >= 1:
        rules["primary_wan_ipv4"] = GatewayIdentityConfig("primary_wan_ipv4", "WAN_PRIMARY_GW", wan.ids[0].lower(), "inet", True, gateways.names[0] if gateways.names else "", "WAN_DHCP")
    if "secondary_wan_airtel_ipv4" not in rules and len(wan.ids) >= 2:
        configured = gateways.names[1] if len(gateways.names) > 1 else ""
        rules["secondary_wan_airtel_ipv4"] = GatewayIdentityConfig("secondary_wan_airtel_ipv4", "OPT1_SECONDARY_GW", assignment_plan.secondary_wan_logical_interface.lower(), "inet", True, configured, "OPT1_DHCP")
    return rules


def load_config(path: str = "config.ini") -> OPNsenseConfig:
    config_path = Path(path).resolve()
    parser = configparser.ConfigParser()
    read_files = parser.read(str(config_path), encoding="utf-8-sig")
    if not read_files:
        raise ConfigError("Configuration file not found: " + str(config_path))

    api = ApiConfig(
        enabled=_bool(_get(parser, "api", "enabled", "false")),
        base_url=_get(parser, "api", "base_url", _get(parser, "management", "base_url")),
        key=_secret(_get(parser, "api", "key")),
        secret=_secret(_get(parser, "api", "secret")),
        verify_ssl=_bool(_get(parser, "api", "verify_ssl", "true"), True),
        timeout=int(_get(parser, "api", "timeout", "30")),
        read_only=_bool(_get(parser, "api", "read_only", "true"), True),
    )
    selenium = SeleniumConfig(
        enabled=_bool(_get(parser, "selenium", "enabled", "false")),
        firefox_binary=_get(parser, "selenium", "firefox_binary"),
        geckodriver=_get(parser, "selenium", "geckodriver", "geckodriver.exe"),
        timeout=int(_get(parser, "selenium", "timeout", "60")),
        implicit_wait=int(_get(parser, "selenium", "implicit_wait", "5")),
        headless=_bool(_get(parser, "selenium", "headless", "false")),
    )
    wan = InterfaceConfig(
        ids=_split_list(_get(parser, "wan", "interface_ids")),
        names=_split_list(_get(parser, "wan", "interface_names")),
        ips=_split_list(_get(parser, "wan", "interface_ips")),
        subnet_bits=_split_list(_get(parser, "wan", "subnet_bits")),
        download_speeds=_split_list(_get(parser, "wan", "download_speeds", _get(parser, "DEFAULT", "WANDownloadSpeed", ""))),
        upload_speeds=_split_list(_get(parser, "wan", "upload_speeds", _get(parser, "DEFAULT", "WANUploadSpeed", ""))),
    )
    gateways = GatewayConfig(
        names=_split_list(_get(parser, "gateway", "names")),
        ips=_split_list(_get(parser, "gateway", "ips")),
        monitor_ips=_split_list(_get(parser, "gateway", "monitor_ips")),
    )
    gateway_groups = GatewayGroupConfig(
        names=_split_list(_get(parser, "gateway_groups", "names", _get(parser, "gateway_group", "names", "PRIMARY_THEN_SECONDARY,SECONDARY_THEN_PRIMARY"))),
        seqs=_split_list(_get(parser, "gateway_groups", "seqs", _get(parser, "gateway_group", "seqs", "12,21"))),
    )
    dhcp = DhcpConfig(
        backend=_get(parser, "dhcp", "backend", "auto").lower(),
        interface=_get(parser, "dhcp", "interface", "lan").lower(),
        range_start=_get(parser, "dhcp", "range_start"),
        range_end=_get(parser, "dhcp", "range_end"),
        default_lease_time=int(_get(parser, "dhcp", "default_lease_time", "0")),
        max_lease_time=int(_get(parser, "dhcp", "max_lease_time", "0")),
    )
    freeradius = FreeRadiusConfig(
        enabled=_bool(_get(parser, "freeradius", "enabled", "true"), True),
        client_name=_get(parser, "freeradius", "client_name", "captive_portal"),
        client_ip=_get(parser, "freeradius", "client_ip", _get(parser, "lan", "ip")),
        shared_secret=_secret(_get(parser, "freeradius", "shared_secret", "")),
        auth_port=int(_get(parser, "freeradius", "auth_port", "1812")),
        acct_port=int(_get(parser, "freeradius", "acct_port", "1813")),
        enable_service=_bool(_get(parser, "freeradius", "enable_service", "true"), True),
        log_authbadpass=_bool(_get(parser, "freeradius", "log_authbadpass", "true"), True),
        log_authgoodpass=_bool(_get(parser, "freeradius", "log_authgoodpass", "true"), True),
        vlanassign=_bool(_get(parser, "freeradius", "vlanassign", "false"), False),
        password_encryption=_get(parser, "freeradius", "password_encryption", "Cleartext-Password"),
        mac_password_source=_get(parser, "freeradius", "mac_password_source", "mac").lower(),
    )
    interface_assignment_plan = InterfaceAssignmentPlanConfig(
        expected_wan_device=_get(parser, "interface_mapping", "expected_wan_device", "vtnet0"),
        expected_lan_device=_get(parser, "interface_mapping", "expected_lan_device", "vtnet1"),
        secondary_wan_business_role=_get(parser, "interface_mapping", "secondary_wan_business_role", "secondary_wan_airtel"),
        secondary_wan_logical_interface=_get(parser, "interface_mapping", "secondary_wan_logical_interface", "opt1").lower(),
        secondary_wan_candidate_device=_get(parser, "interface_mapping", "secondary_wan_candidate_device", "vtnet2"),
        interface_assignment_approved=_bool(_get(parser, "safety", "interface_assignment_approved", "false")),
    )
    module_approvals = ModuleApprovalConfig(
        package_install_approved=_bool(_get(parser, "safety", "package_install_approved", "false")),
        user_manager_approved=_bool(_get(parser, "safety", "user_manager_approved", "false")),
        gateway_group_approved=_bool(_get(parser, "safety", "gateway_group_approved", "false")),
        gateway_monitor_approved=_bool(_get(parser, "safety", "gateway_monitor_approved", "false")),
        dns_resolver_approved=_bool(_get(parser, "safety", "dns_resolver_approved", "false")),
        dns_overrides_approved=_bool(_get(parser, "safety", "dns_overrides_approved", "false")),
        dhcp_server_approved=_bool(_get(parser, "safety", "dhcp_server_approved", "false")),
        dhcp_mappings_approved=_bool(_get(parser, "safety", "dhcp_mappings_approved", "false")),
        freeradius_base_approved=_bool(_get(parser, "safety", "freeradius_base_approved", "false")),
        freeradius_macs_approved=_bool(_get(parser, "safety", "freeradius_macs_approved", "false")),
        freeradius_users_approved=_bool(_get(parser, "safety", "freeradius_users_approved", "false")),
        user_manager_schema_verification_approved=_bool(_get(parser, "safety", "user_manager_schema_verification_approved", "false")),
        gateway_group_schema_verification_approved=_bool(_get(parser, "safety", "gateway_group_schema_verification_approved", "false")),
        gateway_monitor_schema_verification_approved=_bool(_get(parser, "safety", "gateway_monitor_schema_verification_approved", "false")),
        watchdog_approved=_bool(_get(parser, "safety", "watchdog_approved", "false")),
        dyndns_approved=_bool(_get(parser, "safety", "dyndns_approved", "false")),
        wol_approved=_bool(_get(parser, "safety", "wol_approved", "false")),
        pfblocker_approved=_bool(_get(parser, "safety", "blocklists_approved", _get(parser, "safety", "pfblocker_approved", "false"))),
        blocklists_approved=_bool(_get(parser, "safety", "blocklists_approved", _get(parser, "safety", "pfblocker_approved", "false"))),
        limiters_approved=_bool(_get(parser, "safety", "limiters_approved", "false")),
        firewall_approved=_bool(_get(parser, "safety", "firewall_approved", "false")),
        captive_portal_zone_approved=_bool(_get(parser, "safety", "captive_portal_zone_approved", "false")),
        captive_portal_macs_approved=_bool(_get(parser, "safety", "captive_portal_macs_approved", "false")),
        captive_portal_ips_approved=_bool(_get(parser, "safety", "captive_portal_ips_approved", "false")),
        captive_portal_settings_approved=_bool(_get(parser, "safety", "captive_portal_settings_approved", "false")),
        dashboard_approved=_bool(_get(parser, "safety", "dashboard_approved", "false")),
        power_restore_approved=_bool(_get(parser, "safety", "power_restore_approved", "false")),
    )
    selected_capabilities = set(name.lower() for name in _split_list(_get(parser, "packages", "capabilities", "")))
    packages = {}
    for section in parser.sections():
        if section.startswith("package_capability."):
            name = section.split(".", 1)[1]
            section_enabled = _bool(_get(parser, section, "enabled", "true"), True)
            enabled = section_enabled and (not selected_capabilities or name.lower() in selected_capabilities)
            packages[name] = PackageCapability(
                name=name,
                enabled=enabled,
                package_name=_get(parser, section, "package_name"),
                required_for=_get(parser, section, "required_for"),
                verified=_bool(_get(parser, section, "verified", "false")),
            )

    result = OPNsenseConfig(
        path=config_path,
        platform=_get(parser, "platform", "name", "opnsense").lower(),
        dry_run=_bool(_get(parser, "automation", "dry_run", "true"), True),
        management_base_url=_get(parser, "management", "base_url", "https://192.168.1.1"),
        api=api,
        selenium=selenium,
        log_file=_get(parser, "logging", "log_file", "logs\\opnsense_automation.log"),
        log_max_bytes=int(_get(parser, "logging", "max_bytes", "1048576")),
        log_backup_count=int(_get(parser, "logging", "backup_count", "5")),
        log_level=_get(parser, "logging", "level", "INFO").upper(),
        hostname=_get(parser, "system", "hostname", "opnsense"),
        domain=_get(parser, "system", "domain", "localdomain"),
        timezone=_get(parser, "system", "timezone", "UTC"),
        ipv6_enabled=_bool(_get(parser, "system", "ipv6_enabled", "false")),
        lan_interface_id=_get(parser, "lan", "interface_id", "lan").lower(),
        lan_ip=_get(parser, "lan", "ip"),
        lan_subnet_bits=_get(parser, "lan", "subnet_bits", "24"),
        wan=wan,
        gateways=gateways,
        gateway_groups=gateway_groups,
        gateway_identities={},
        module_approvals=module_approvals,
        dns_servers=_split_list(_get(parser, "dns", "servers")),
        dhcp=dhcp,
        freeradius=freeradius,
        interface_assignment_plan=interface_assignment_plan,
        packages=packages,
    )
    object.__setattr__(result, "gateway_identities", _load_gateway_identities(parser, wan, gateways, interface_assignment_plan))
    validate_config(result)
    return result


def validate_config(config: OPNsenseConfig) -> None:
    errors = []
    try:
        if config.platform != "opnsense":
            errors.append("[platform] name must be opnsense")
        if not config.management_base_url.startswith(("http://", "https://")):
            errors.append("[management] base_url must start with http:// or https://")
        if config.api.enabled:
            if not config.api.key:
                errors.append("[api] key is required when API is enabled")
            if not config.api.secret:
                errors.append("[api] secret is required when API is enabled")
            if not config.api.base_url.startswith(("http://", "https://")):
                errors.append("[api] base_url must start with http:// or https://")
        if len(config.wan.ids) != len(config.wan.names) or len(config.wan.ids) != len(config.wan.ips) or len(config.wan.ids) != len(config.wan.subnet_bits):
            errors.append("WAN interface ids/names/ips/subnet_bits counts must match")
        if len(config.gateways.names) != len(config.gateways.ips) or len(config.gateways.names) != len(config.gateways.monitor_ips):
            errors.append("Gateway names/ips/monitor_ips counts must match")
        if len(config.gateways.names) not in (0, len(config.wan.ids)):
            errors.append("Gateway count must be zero or match WAN interface count")
        if len(config.gateway_groups.names) != len(config.gateway_groups.seqs):
            errors.append("Gateway group names/seqs counts must match")
        if len(set([x.lower() for x in config.wan.ids])) != len(config.wan.ids):
            errors.append("WAN interface IDs must be unique")
        if len(set([x.lower() for x in config.gateways.names])) != len(config.gateways.names):
            errors.append("Gateway names must be unique")
        if not config.interface_assignment_plan.secondary_wan_candidate_device:
            errors.append("[interface_mapping] secondary_wan_candidate_device is required")
        if not config.interface_assignment_plan.secondary_wan_logical_interface:
            errors.append("[interface_mapping] secondary_wan_logical_interface is required")
        _validate_ip(config.lan_ip, "[lan] ip")
        _validate_subnet_bits(config.lan_subnet_bits, "[lan] subnet_bits")
        for index, ip in enumerate(config.wan.ips):
            _validate_ip(ip, "[wan] interface_ips[" + str(index) + "]", allow_dhcp=True)
        for index, bits in enumerate(config.wan.subnet_bits):
            _validate_subnet_bits(bits, "[wan] subnet_bits[" + str(index) + "]", allow_dhcp=True)
        for index, ip in enumerate(config.gateways.ips):
            _validate_ip(ip, "[gateway] ips[" + str(index) + "]", allow_dhcp=True)
        for index, ip in enumerate(config.gateways.monitor_ips):
            _validate_ip(ip, "[gateway] monitor_ips[" + str(index) + "]")
        for index, ip in enumerate(config.dns_servers):
            _validate_ip(ip, "[dns] servers[" + str(index) + "]")
        if config.freeradius.enabled:
            if not config.freeradius.client_name:
                errors.append("[freeradius] client_name is required when enabled")
            _validate_ip(config.freeradius.client_ip, "[freeradius] client_ip")
            if config.freeradius.auth_port < 1 or config.freeradius.auth_port > 65535:
                errors.append("[freeradius] auth_port must be between 1 and 65535")
            if config.freeradius.acct_port < 1 or config.freeradius.acct_port > 65535:
                errors.append("[freeradius] acct_port must be between 1 and 65535")
            if config.freeradius.password_encryption not in ("Cleartext-Password", "NT-Password"):
                errors.append("[freeradius] password_encryption must be Cleartext-Password or NT-Password")
            if config.freeradius.mac_password_source not in ("mac", "shared_secret"):
                errors.append("[freeradius] mac_password_source must be mac or shared_secret")
        _validate_ip(config.dhcp.range_start, "[dhcp] range_start")
        _validate_ip(config.dhcp.range_end, "[dhcp] range_end")
        if ipaddress.ip_address(config.dhcp.range_start) > ipaddress.ip_address(config.dhcp.range_end):
            errors.append("DHCP range_start must be less than or equal to range_end")
        if config.dhcp.default_lease_time <= 0 or config.dhcp.max_lease_time <= 0:
            errors.append("DHCP lease times must be positive")
        if config.dhcp.default_lease_time > config.dhcp.max_lease_time:
            errors.append("default_lease_time must not exceed max_lease_time")
        for name, rule in config.gateway_identities.items():
            if not rule.interface:
                errors.append("Gateway identity " + name + " requires interface")
            if rule.ipprotocol not in ("inet", "inet6"):
                errors.append("Gateway identity " + name + " has invalid ipprotocol")
        for capability in config.packages.values():
            if capability.enabled and not capability.package_name:
                errors.append("Package capability " + capability.name + " is enabled but package_name is empty")
    except ConfigError as exc:
        errors.append(str(exc))
    if errors:
        raise ConfigError("Configuration validation failed: " + "; ".join(errors))




