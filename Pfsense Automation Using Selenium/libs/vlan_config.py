"""Configuration and validation for the VLAN segmentation enhancement."""

from __future__ import annotations

import configparser
import ipaddress
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


TRUE_VALUES = {"1", "true", "yes", "on", "enabled"}
FALSE_VALUES = {"0", "false", "no", "off", "disabled"}
INTERFACE_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9 _.-]{0,62}$")


class VlanConfigurationError(ValueError):
    """Raised when VLAN configuration cannot be applied safely."""


def _bool(section: configparser.SectionProxy, key: str, default: bool) -> bool:
    value = section.get(key, fallback=str(default)).strip().lower()
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    raise VlanConfigurationError(f"{section.name}.{key} must be boolean")


def _csv(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def _optional_int(section: configparser.SectionProxy, key: str) -> int | None:
    value = section.get(key, fallback="").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise VlanConfigurationError(f"{section.name}.{key} must be an integer") from exc


@dataclass(frozen=True)
class FirewallRule:
    name: str
    vlan_section: str
    action: str
    protocol: str
    source_type: str = "any"
    source: str = ""
    source_ports: str = ""
    destination_type: str = "any"
    destination: str = ""
    destination_ports: str = ""
    gateway: str = ""
    description: str = ""
    enabled: bool = True


@dataclass(frozen=True)
class VlanDefinition:
    section: str
    vlan_id: int
    parent_interface: str
    description: str
    interface_name: str
    enabled: bool
    ipv4_address: str
    ipv4_subnet_bits: int
    ipv6_enabled: bool
    ipv6_address: str
    ipv6_subnet_bits: int | None
    gateway: str
    mtu: int | None
    mss: int | None
    dhcp_enabled: bool
    dhcp_start: str
    dhcp_end: str
    dns_servers: tuple[str, ...]
    lease_time: int | None
    default_rules: tuple[str, ...] = field(default_factory=tuple)
    blocked_networks: tuple[str, ...] = field(default_factory=tuple)

    @property
    def network(self) -> ipaddress.IPv4Network:
        return ipaddress.ip_network(
            f"{self.ipv4_address}/{self.ipv4_subnet_bits}", strict=False
        )


@dataclass(frozen=True)
class VlanConfiguration:
    vlans: tuple[VlanDefinition, ...]
    firewall_rules: tuple[FirewallRule, ...]
    rollback_on_failure: bool = True
    log_file: str = "vlan_segmentation.log"
    log_max_bytes: int = 1048576
    log_backup_count: int = 5


def _parse_vlan(section: configparser.SectionProxy) -> VlanDefinition:
    try:
        vlan_id = section.getint("vlan_id", fallback=0)
        subnet_bits = section.getint("ipv4_subnet_bits", fallback=0)
    except (ValueError, TypeError) as exc:
        raise VlanConfigurationError(f"{section.name}: VLAN ID/subnet is invalid") from exc

    description = section.get("description", fallback="").strip()
    interface_name = section.get("interface_name", fallback="").strip()
    ipv4_address = section.get("ipv4_address", fallback="").strip()
    enabled = _bool(section, "enabled", False)
    if enabled and (not description or not interface_name or not ipv4_address):
        raise VlanConfigurationError(
            f"{section.name}: description, interface_name, and ipv4_address are required"
        )
    if "\n" in description or "\r" in description:
        raise VlanConfigurationError(f"{section.name}.description cannot contain newlines")

    return VlanDefinition(
        section=section.name,
        vlan_id=vlan_id,
        parent_interface=section.get("parent_interface", fallback="").strip(),
        description=description,
        interface_name=interface_name,
        enabled=enabled,
        ipv4_address=ipv4_address,
        ipv4_subnet_bits=subnet_bits,
        ipv6_enabled=_bool(section, "ipv6_enabled", False),
        ipv6_address=section.get("ipv6_address", fallback="").strip(),
        ipv6_subnet_bits=_optional_int(section, "ipv6_subnet_bits"),
        gateway=section.get("gateway", fallback="").strip(),
        mtu=_optional_int(section, "mtu"),
        mss=_optional_int(section, "mss"),
        dhcp_enabled=_bool(section, "dhcp_enabled", False),
        dhcp_start=section.get("dhcp_start", fallback="").strip(),
        dhcp_end=section.get("dhcp_end", fallback="").strip(),
        dns_servers=tuple(_csv(section.get("dns_servers", fallback=""))),
        lease_time=_optional_int(section, "lease_time"),
        default_rules=tuple(_csv(section.get("default_rules", fallback=""))),
        blocked_networks=tuple(_csv(section.get("blocked_networks", fallback=""))),
    )


def _parse_rule(section: configparser.SectionProxy) -> FirewallRule:
    name = section.get("name", fallback=section.name).strip()
    vlan_section = section.get("vlan_section", fallback="").strip()
    if not vlan_section:
        raise VlanConfigurationError(f"{section.name}.vlan_section is required")
    return FirewallRule(
        name=name,
        vlan_section=vlan_section,
        action=section.get("action", fallback="pass").strip(),
        protocol=section.get("protocol", fallback="any").strip(),
        source_type=section.get("source_type", fallback="any").strip(),
        source=section.get("source", fallback="").strip(),
        source_ports=section.get("source_ports", fallback="").strip(),
        destination_type=section.get("destination_type", fallback="any").strip(),
        destination=section.get("destination", fallback="").strip(),
        destination_ports=section.get("destination_ports", fallback="").strip(),
        gateway=section.get("gateway", fallback="").strip(),
        description=section.get("description", fallback=name).strip(),
        enabled=_bool(section, "enabled", True),
    )


def load_vlan_configuration(path: str | Path = "vlan.ini") -> VlanConfiguration:
    parser = configparser.ConfigParser(interpolation=None)
    config_path = Path(path)
    if not config_path.is_absolute():
        config_path = Path(__file__).resolve().parent.parent / config_path
    if not config_path.exists():
        raise VlanConfigurationError(f"VLAN configuration file not found: {config_path}")
    parser.read(config_path, encoding="utf-8")

    vlans = tuple(_parse_vlan(parser[name]) for name in parser.sections() if name.lower().startswith("vlan_"))
    rules = tuple(_parse_rule(parser[name]) for name in parser.sections() if name.lower().startswith("firewall_"))
    configuration = VlanConfiguration(
        vlans=vlans,
        firewall_rules=rules,
        rollback_on_failure=_bool(parser["global"], "rollback_on_failure", True)
        if parser.has_section("global")
        else True,
        log_file=parser["global"].get("log_file", fallback="vlan_segmentation.log")
        if parser.has_section("global")
        else "vlan_segmentation.log",
        log_max_bytes=parser["global"].getint("log_max_bytes", fallback=1048576)
        if parser.has_section("global")
        else 1048576,
        log_backup_count=parser["global"].getint("log_backup_count", fallback=5)
        if parser.has_section("global")
        else 5,
    )
    validate_vlan_configuration(configuration)
    return configuration


def _valid_ip(value: str, field_name: str) -> ipaddress._BaseAddress:
    try:
        return ipaddress.ip_address(value)
    except ValueError as exc:
        raise VlanConfigurationError(f"{field_name} is not a valid IP address: {value}") from exc


def _valid_network(value: str, field_name: str) -> ipaddress._BaseNetwork:
    try:
        return ipaddress.ip_network(value, strict=False)
    except ValueError as exc:
        raise VlanConfigurationError(f"{field_name} is not a valid network: {value}") from exc


def validate_vlan_configuration(
    configuration: VlanConfiguration,
    existing_interface_names: Iterable[str] = (),
    existing_networks: Iterable[str] = (),
) -> None:
    vlan_ids: set[int] = set()
    interface_names = {name.strip().lower() for name in existing_interface_names if name.strip()}
    networks: list[tuple[str, ipaddress._BaseNetwork]] = [
        ("existing network", _valid_network(value, "existing network")) for value in existing_networks
    ]
    sections = {vlan.section for vlan in configuration.vlans}

    for vlan in configuration.vlans:
        if not vlan.enabled:
            continue
        if not 1 <= vlan.vlan_id <= 4094:
            raise VlanConfigurationError(f"{vlan.section}.vlan_id must be between 1 and 4094")
        if vlan.vlan_id in vlan_ids:
            raise VlanConfigurationError(f"duplicate VLAN ID: {vlan.vlan_id}")
        vlan_ids.add(vlan.vlan_id)
        if not vlan.parent_interface:
            raise VlanConfigurationError(f"{vlan.section}.parent_interface is required")
        if not INTERFACE_NAME_RE.fullmatch(vlan.interface_name):
            raise VlanConfigurationError(f"invalid interface name: {vlan.interface_name}")
        if vlan.interface_name.lower() in interface_names:
            raise VlanConfigurationError(f"duplicate interface name: {vlan.interface_name}")
        interface_names.add(vlan.interface_name.lower())
        if not 1 <= vlan.ipv4_subnet_bits <= 32:
            raise VlanConfigurationError(f"invalid IPv4 subnet for {vlan.section}")
        _valid_ip(vlan.ipv4_address, f"{vlan.section}.ipv4_address")
        network = vlan.network
        address = ipaddress.ip_address(vlan.ipv4_address)
        if address not in network or address in {network.network_address, network.broadcast_address}:
            raise VlanConfigurationError(f"{vlan.section}.ipv4_address is not a usable host in its subnet")
        for name, other in networks:
            if network.overlaps(other):
                raise VlanConfigurationError(f"{vlan.section} overlaps {name}: {network}")
        networks.append((vlan.section, network))
        if vlan.gateway:
            gateway = _valid_ip(vlan.gateway, f"{vlan.section}.gateway")
            if gateway not in network or gateway in {network.network_address, network.broadcast_address}:
                raise VlanConfigurationError(f"{vlan.section}.gateway is not a usable host in its subnet")
        if vlan.ipv6_enabled:
            if not vlan.ipv6_address or vlan.ipv6_subnet_bits is None:
                raise VlanConfigurationError(f"{vlan.section}: IPv6 address/subnet is required when enabled")
            _valid_ip(vlan.ipv6_address, f"{vlan.section}.ipv6_address")
            if not 1 <= vlan.ipv6_subnet_bits <= 128:
                raise VlanConfigurationError(f"invalid IPv6 subnet for {vlan.section}")
        if vlan.mtu is not None and not 576 <= vlan.mtu <= 9000:
            raise VlanConfigurationError(f"{vlan.section}.mtu must be between 576 and 9000")
        if vlan.mss is not None and not 576 <= vlan.mss <= 65535:
            raise VlanConfigurationError(f"{vlan.section}.mss is invalid")
        if vlan.dhcp_enabled:
            if not vlan.dhcp_start or not vlan.dhcp_end:
                raise VlanConfigurationError(f"{vlan.section}: DHCP start/end are required")
            start = _valid_ip(vlan.dhcp_start, f"{vlan.section}.dhcp_start")
            end = _valid_ip(vlan.dhcp_end, f"{vlan.section}.dhcp_end")
            if (
                start.version != 4
                or end.version != 4
                or start not in network
                or end not in network
                or start in {network.network_address, network.broadcast_address}
                or end in {network.network_address, network.broadcast_address}
                or int(start) > int(end)
            ):
                raise VlanConfigurationError(f"invalid DHCP range in {vlan.section}")
        for dns in vlan.dns_servers:
            _valid_ip(dns, f"{vlan.section}.dns_servers")
        for blocked in vlan.blocked_networks:
            _valid_network(blocked, f"{vlan.section}.blocked_networks")
        if "wan" in {name.lower() for name in vlan.default_rules} and not vlan.blocked_networks:
            raise VlanConfigurationError(
                f"{vlan.section}: default_rules=wan requires blocked_networks"
            )
        unsupported_rules = {name.lower() for name in vlan.default_rules} - {"dhcp", "dns", "wan"}
        if unsupported_rules:
            raise VlanConfigurationError(
                f"{vlan.section}: unsupported default rule(s): {', '.join(sorted(unsupported_rules))}"
            )

    for rule in configuration.firewall_rules:
        if rule.vlan_section not in sections:
            raise VlanConfigurationError(f"{rule.name} references unknown {rule.vlan_section}")
        if rule.enabled and (not rule.action or not rule.protocol):
            raise VlanConfigurationError(f"{rule.name}: action and protocol are required")
        if not rule.description or "\n" in rule.description or "\r" in rule.description:
            raise VlanConfigurationError(f"invalid firewall rule description: {rule.name}")
