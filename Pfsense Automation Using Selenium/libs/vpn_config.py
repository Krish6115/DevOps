"""Configuration and validation for VPN automation."""

from __future__ import annotations

import configparser
import ipaddress
import re
from dataclasses import dataclass
from pathlib import Path


TRUE_VALUES = {"1", "true", "yes", "on", "enabled"}
FALSE_VALUES = {"0", "false", "no", "off", "disabled"}
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 _.-]{0,63}$")
INTERFACE_RE = re.compile(r"^[A-Za-z0-9_|.-]{1,64}$")


class VpnConfigurationError(ValueError):
    """Raised when VPN configuration is invalid or unsafe."""


def _bool(section: configparser.SectionProxy, key: str, default: bool) -> bool:
    value = section.get(key, fallback=str(default)).strip().lower()
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    raise VpnConfigurationError(f"{section.name}.{key} must be boolean")


def _csv(value: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in value.split(",") if part.strip())


def _optional_int(section: configparser.SectionProxy, key: str) -> int | None:
    value = section.get(key, fallback="").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise VpnConfigurationError(f"{section.name}.{key} must be an integer") from exc


@dataclass(frozen=True)
class VpnDefinition:
    section: str
    enabled: bool
    vpn_type: str
    name: str
    mode: str
    disabled: bool
    interface: str
    protocol: str
    local_port: int
    tunnel_network: str
    tunnel_networkv6: str
    local_networks: tuple[str, ...]
    remote_networks: tuple[str, ...]
    dns_servers: tuple[str, ...]
    dns_domain: str
    mtu: int | None
    keepalive_interval: int | None
    keepalive_timeout: int | None
    max_clients: int | None
    data_ciphers: tuple[str, ...]
    fallback_cipher: str
    digest: str
    compression: str
    topology: str
    use_auto_shared_key: bool
    shared_key: str
    create_wan_rule: bool
    wan_rule_description: str
    allow_source: str
    allow_destination: str
    allow_destination_port: int | None
    monitoring_enabled: bool


@dataclass(frozen=True)
class VpnConfiguration:
    enabled: bool
    vpns: tuple[VpnDefinition, ...]
    log_file: str = "vpn_automation.log"
    log_max_bytes: int = 1048576
    log_backup_count: int = 5
    rollback_on_failure: bool = False


def _parse_vpn(section: configparser.SectionProxy) -> VpnDefinition:
    port = section.getint("local_port", fallback=0)
    return VpnDefinition(
        section=section.name,
        enabled=_bool(section, "enabled", False),
        vpn_type=section.get("vpn_type", fallback="openvpn").strip().lower(),
        name=section.get("name", fallback=section.name).strip(),
        mode=section.get("mode", fallback="p2p_shared_key").strip(),
        disabled=_bool(section, "disabled", False),
        interface=section.get("interface", fallback="wan").strip(),
        protocol=section.get("protocol", fallback="UDP4").strip(),
        local_port=port,
        tunnel_network=section.get("tunnel_network", fallback="").strip(),
        tunnel_networkv6=section.get("tunnel_networkv6", fallback="").strip(),
        local_networks=_csv(section.get("local_networks", fallback="")),
        remote_networks=_csv(section.get("remote_networks", fallback="")),
        dns_servers=_csv(section.get("dns_servers", fallback="")),
        dns_domain=section.get("dns_domain", fallback="").strip(),
        mtu=_optional_int(section, "mtu"),
        keepalive_interval=_optional_int(section, "keepalive_interval"),
        keepalive_timeout=_optional_int(section, "keepalive_timeout"),
        max_clients=_optional_int(section, "max_clients"),
        data_ciphers=_csv(section.get("data_ciphers", fallback="AES-256-GCM,AES-128-GCM")),
        fallback_cipher=section.get("fallback_cipher", fallback="AES-256-CBC").strip(),
        digest=section.get("digest", fallback="SHA256").strip(),
        compression=section.get("compression", fallback="no").strip(),
        topology=section.get("topology", fallback="subnet").strip(),
        use_auto_shared_key=_bool(section, "use_auto_shared_key", True),
        shared_key=section.get("shared_key", fallback="").strip(),
        create_wan_rule=_bool(section, "create_wan_rule", False),
        wan_rule_description=section.get("wan_rule_description", fallback="").strip(),
        allow_source=section.get("allow_source", fallback="any").strip(),
        allow_destination=section.get("allow_destination", fallback="wan_address").strip(),
        allow_destination_port=_optional_int(section, "allow_destination_port"),
        monitoring_enabled=_bool(section, "monitoring_enabled", False),
    )


def load_vpn_configuration(path: str | Path = "vpn.ini") -> VpnConfiguration:
    parser = configparser.ConfigParser(interpolation=None)
    config_path = Path(path)
    if not config_path.is_absolute():
        config_path = Path(__file__).resolve().parent.parent / config_path
    if not config_path.exists():
        raise VpnConfigurationError(f"VPN configuration file not found: {config_path}")
    parser.read(config_path, encoding="utf-8")

    global_section = parser["global"] if parser.has_section("global") else None
    configuration = VpnConfiguration(
        enabled=_bool(global_section, "enabled", True) if global_section else True,
        vpns=tuple(
            _parse_vpn(parser[name])
            for name in parser.sections()
            if name.lower().startswith("vpn_")
        ),
        log_file=global_section.get("log_file", fallback="vpn_automation.log")
        if global_section
        else "vpn_automation.log",
        log_max_bytes=global_section.getint("log_max_bytes", fallback=1048576)
        if global_section
        else 1048576,
        log_backup_count=global_section.getint("log_backup_count", fallback=5)
        if global_section
        else 5,
        rollback_on_failure=_bool(global_section, "rollback_on_failure", False)
        if global_section
        else False,
    )
    validate_vpn_configuration(configuration)
    return configuration


def _valid_network(value: str, field_name: str) -> ipaddress._BaseNetwork:
    try:
        return ipaddress.ip_network(value, strict=False)
    except ValueError as exc:
        raise VpnConfigurationError(f"{field_name} is not a valid network: {value}") from exc


def _valid_ip(value: str, field_name: str) -> ipaddress._BaseAddress:
    try:
        return ipaddress.ip_address(value)
    except ValueError as exc:
        raise VpnConfigurationError(f"{field_name} is not a valid IP address: {value}") from exc


def _validate_shared_key(value: str, field_name: str) -> None:
    if not value:
        return
    if "BEGIN OpenVPN Static key V1" not in value or "END OpenVPN Static key V1" not in value:
        raise VpnConfigurationError(f"{field_name} is not an OpenVPN static key block")


def validate_vpn_configuration(configuration: VpnConfiguration) -> None:
    if not configuration.enabled:
        return
    names: set[str] = set()
    ports: set[tuple[str, str, int]] = set()
    networks: list[tuple[str, ipaddress._BaseNetwork]] = []
    supported_types = {"openvpn"}
    supported_modes = {"p2p_shared_key"}
    supported_protocols = {"UDP4", "UDP6", "TCP4", "TCP6", "UDP", "TCP", "udp4", "udp6", "tcp4", "tcp6", "udp", "tcp"}

    for vpn in configuration.vpns:
        if not vpn.enabled:
            continue
        if vpn.vpn_type not in supported_types:
            raise VpnConfigurationError(f"{vpn.section}.vpn_type is unsupported: {vpn.vpn_type}")
        if vpn.mode not in supported_modes:
            raise VpnConfigurationError(f"{vpn.section}.mode is unsupported: {vpn.mode}")
        if not NAME_RE.fullmatch(vpn.name):
            raise VpnConfigurationError(f"{vpn.section}.name is invalid")
        if vpn.name.lower() in names:
            raise VpnConfigurationError(f"duplicate VPN name: {vpn.name}")
        names.add(vpn.name.lower())
        if not INTERFACE_RE.fullmatch(vpn.interface):
            raise VpnConfigurationError(f"{vpn.section}.interface is invalid")
        if vpn.protocol not in supported_protocols:
            raise VpnConfigurationError(f"{vpn.section}.protocol is unsupported: {vpn.protocol}")
        if not 1 <= vpn.local_port <= 65535:
            raise VpnConfigurationError(f"{vpn.section}.local_port must be 1-65535")
        port_key = (vpn.interface.lower(), vpn.protocol.lower(), vpn.local_port)
        if port_key in ports:
            raise VpnConfigurationError(f"duplicate VPN listener: {vpn.interface}/{vpn.protocol}/{vpn.local_port}")
        ports.add(port_key)
        if not vpn.tunnel_network:
            raise VpnConfigurationError(f"{vpn.section}.tunnel_network is required")
        tunnel = _valid_network(vpn.tunnel_network, f"{vpn.section}.tunnel_network")
        if tunnel.version != 4:
            raise VpnConfigurationError(f"{vpn.section}.tunnel_network must be IPv4")
        if tunnel.prefixlen < 24 or tunnel.prefixlen > 30:
            raise VpnConfigurationError(f"{vpn.section}.tunnel_network must be /24 through /30")
        networks.append((vpn.section + ".tunnel_network", tunnel))
        if vpn.tunnel_networkv6:
            _valid_network(vpn.tunnel_networkv6, f"{vpn.section}.tunnel_networkv6")
        for value in vpn.local_networks:
            network = _valid_network(value, f"{vpn.section}.local_networks")
            for name, other in networks:
                if network.overlaps(other):
                    raise VpnConfigurationError(f"{vpn.section}.local_networks overlaps {name}: {network}")
            networks.append((vpn.section + ".local_networks", network))
        for value in vpn.remote_networks:
            _valid_network(value, f"{vpn.section}.remote_networks")
        for dns in vpn.dns_servers:
            _valid_ip(dns, f"{vpn.section}.dns_servers")
        if vpn.mtu is not None and not 576 <= vpn.mtu <= 9000:
            raise VpnConfigurationError(f"{vpn.section}.mtu must be between 576 and 9000")
        if vpn.keepalive_interval is not None and not 1 <= vpn.keepalive_interval <= 3600:
            raise VpnConfigurationError(f"{vpn.section}.keepalive_interval is invalid")
        if vpn.keepalive_timeout is not None and not 2 <= vpn.keepalive_timeout <= 7200:
            raise VpnConfigurationError(f"{vpn.section}.keepalive_timeout is invalid")
        if (
            vpn.keepalive_interval is not None
            and vpn.keepalive_timeout is not None
            and vpn.keepalive_timeout <= vpn.keepalive_interval
        ):
            raise VpnConfigurationError(f"{vpn.section}: keepalive_timeout must exceed keepalive_interval")
        if vpn.max_clients is not None and not 1 <= vpn.max_clients <= 4096:
            raise VpnConfigurationError(f"{vpn.section}.max_clients is invalid")
        if not vpn.data_ciphers:
            raise VpnConfigurationError(f"{vpn.section}.data_ciphers is required")
        if vpn.create_wan_rule and vpn.allow_source.lower() == "any":
            raise VpnConfigurationError(
                f"{vpn.section}.create_wan_rule requires a restricted allow_source, not any"
            )
        if vpn.create_wan_rule and vpn.allow_destination_port not in {None, vpn.local_port}:
            raise VpnConfigurationError(
                f"{vpn.section}.allow_destination_port must match local_port"
            )
        if not vpn.use_auto_shared_key:
            _validate_shared_key(vpn.shared_key, f"{vpn.section}.shared_key")
