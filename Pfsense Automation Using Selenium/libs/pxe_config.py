"""Configuration and validation for DHCP/PXE boot automation."""

from __future__ import annotations

import configparser
import ipaddress
import re
from dataclasses import dataclass, field
from pathlib import Path


TRUE_VALUES = {"1", "true", "yes", "on", "enabled"}
FALSE_VALUES = {"0", "false", "no", "off", "disabled"}
INTERFACE_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{0,31}$")
BOOT_FILE_RE = re.compile(r"^[A-Za-z0-9_./:-]{1,255}$")


class PxeConfigurationError(ValueError):
    """Raised when DHCP/PXE configuration is invalid or unsafe."""


def _bool(section: configparser.SectionProxy, key: str, default: bool) -> bool:
    value = section.get(key, fallback=str(default)).strip().lower()
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    raise PxeConfigurationError(f"{section.name}.{key} must be boolean")


def _csv(value: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in value.split(",") if part.strip())


def _optional_int(section: configparser.SectionProxy, key: str) -> int | None:
    value = section.get(key, fallback="").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise PxeConfigurationError(f"{section.name}.{key} must be an integer") from exc


@dataclass(frozen=True)
class PxeCustomOption:
    section: str
    pxe_section: str
    number: int
    item_type: str
    value: str
    enabled: bool = True


@dataclass(frozen=True)
class PxeEnvironment:
    section: str
    enabled: bool
    interface: str
    description: str
    dhcp_enabled: bool | None
    dhcp_start: str
    dhcp_end: str
    gateway: str
    dns_servers: tuple[str, ...]
    lease_time: int | None
    max_lease_time: int | None
    network_boot_enabled: bool
    next_server: str
    boot_filename: str
    bios_filename: str
    uefi_32_filename: str
    uefi_64_filename: str
    uefi_32_arm_filename: str
    uefi_64_arm_filename: str
    http_boot_url: str
    root_path: str
    tftp_server: str
    custom_options: tuple[PxeCustomOption, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class PxeServerConfiguration:
    enabled: bool = False
    install_package: bool = True
    package_name: str = "tftpd"
    bind_ip: str = ""
    ipv4_only: bool = True
    max_block_size: int | None = None
    write_access: bool = False
    request_logging: bool = True
    start_service: bool = True
    verify_service: bool = True
    boot_files: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class PxeConfiguration:
    enabled: bool
    server: PxeServerConfiguration
    environments: tuple[PxeEnvironment, ...]
    log_file: str = "pxe_boot.log"
    log_max_bytes: int = 1048576
    log_backup_count: int = 5
    rollback_on_failure: bool = False


def _parse_dhcp_enabled(section: configparser.SectionProxy) -> bool | None:
    value = section.get("dhcp_enabled", fallback="preserve").strip().lower()
    if value in {"", "preserve", "unchanged"}:
        return None
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    raise PxeConfigurationError(f"{section.name}.dhcp_enabled must be true, false, or preserve")


def _parse_option(section: configparser.SectionProxy) -> PxeCustomOption:
    try:
        number = section.getint("number")
    except (ValueError, TypeError) as exc:
        raise PxeConfigurationError(f"{section.name}.number must be an integer") from exc
    return PxeCustomOption(
        section=section.name,
        pxe_section=section.get("pxe_section", fallback="").strip(),
        number=number,
        item_type=section.get("item_type", fallback="text").strip(),
        value=section.get("value", fallback="").strip(),
        enabled=_bool(section, "enabled", True),
    )


def _parse_environment(section: configparser.SectionProxy) -> PxeEnvironment:
    return PxeEnvironment(
        section=section.name,
        enabled=_bool(section, "enabled", False),
        interface=section.get("interface", fallback="").strip(),
        description=section.get("description", fallback=section.name).strip(),
        dhcp_enabled=_parse_dhcp_enabled(section),
        dhcp_start=section.get("dhcp_start", fallback="").strip(),
        dhcp_end=section.get("dhcp_end", fallback="").strip(),
        gateway=section.get("gateway", fallback="").strip(),
        dns_servers=_csv(section.get("dns_servers", fallback="")),
        lease_time=_optional_int(section, "lease_time"),
        max_lease_time=_optional_int(section, "max_lease_time"),
        network_boot_enabled=_bool(section, "network_boot_enabled", True),
        next_server=section.get("next_server", fallback="").strip(),
        boot_filename=section.get("boot_filename", fallback="").strip(),
        bios_filename=section.get("bios_filename", fallback="").strip(),
        uefi_32_filename=section.get("uefi_32_filename", fallback="").strip(),
        uefi_64_filename=section.get("uefi_64_filename", fallback="").strip(),
        uefi_32_arm_filename=section.get("uefi_32_arm_filename", fallback="").strip(),
        uefi_64_arm_filename=section.get("uefi_64_arm_filename", fallback="").strip(),
        http_boot_url=section.get("http_boot_url", fallback="").strip(),
        root_path=section.get("root_path", fallback="").strip(),
        tftp_server=section.get("tftp_server", fallback="").strip(),
    )


def _parse_server(parser: configparser.ConfigParser) -> PxeServerConfiguration:
    if not parser.has_section("pxe_server"):
        return PxeServerConfiguration()
    section = parser["pxe_server"]
    return PxeServerConfiguration(
        enabled=_bool(section, "enabled", False),
        install_package=_bool(section, "install_package", True),
        package_name=section.get("package_name", fallback="tftpd").strip(),
        bind_ip=section.get("bind_ip", fallback="").strip(),
        ipv4_only=_bool(section, "ipv4_only", True),
        max_block_size=_optional_int(section, "max_block_size"),
        write_access=_bool(section, "write_access", False),
        request_logging=_bool(section, "request_logging", True),
        start_service=_bool(section, "start_service", True),
        verify_service=_bool(section, "verify_service", True),
        boot_files=_csv(section.get("boot_files", fallback="")),
    )


def load_pxe_configuration(path: str | Path = "pxe.ini") -> PxeConfiguration:
    parser = configparser.ConfigParser(interpolation=None)
    config_path = Path(path)
    if not config_path.is_absolute():
        config_path = Path(__file__).resolve().parent.parent / config_path
    if not config_path.exists():
        raise PxeConfigurationError(f"PXE configuration file not found: {config_path}")
    parser.read(config_path, encoding="utf-8")

    options = tuple(
        _parse_option(parser[name])
        for name in parser.sections()
        if name.lower().startswith("pxe_option_")
    )
    environments = []
    for name in parser.sections():
        if (
            not name.lower().startswith("pxe_")
            or name.lower().startswith("pxe_option_")
            or name.lower() == "pxe_server"
        ):
            continue
        environment = _parse_environment(parser[name])
        environment_options = tuple(
            option
            for option in options
            if option.enabled and option.pxe_section.lower() == environment.section.lower()
        )
        environments.append(
            PxeEnvironment(
                **{
                    **environment.__dict__,
                    "custom_options": environment_options,
                }
            )
        )

    global_section = parser["global"] if parser.has_section("global") else None
    configuration = PxeConfiguration(
        enabled=_bool(global_section, "enabled", True) if global_section else True,
        server=_parse_server(parser),
        environments=tuple(environments),
        log_file=global_section.get("log_file", fallback="pxe_boot.log")
        if global_section
        else "pxe_boot.log",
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
    validate_pxe_configuration(configuration)
    return configuration


def _valid_ip(value: str, field_name: str) -> ipaddress.IPv4Address:
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise PxeConfigurationError(f"{field_name} is not a valid IP address: {value}") from exc
    if address.version != 4:
        raise PxeConfigurationError(f"{field_name} must be an IPv4 address: {value}")
    return address


def _valid_network(value: str, field_name: str) -> ipaddress.IPv4Network:
    try:
        network = ipaddress.ip_network(value, strict=False)
    except ValueError as exc:
        raise PxeConfigurationError(f"{field_name} is not a valid network: {value}") from exc
    if network.version != 4:
        raise PxeConfigurationError(f"{field_name} must be an IPv4 network: {value}")
    return network


def _validate_file_value(value: str, field_name: str) -> None:
    if not value:
        return
    if "\n" in value or "\r" in value:
        raise PxeConfigurationError(f"{field_name} cannot contain newlines")
    if "\\" in value:
        raise PxeConfigurationError(f"{field_name} must use forward slashes")
    if not BOOT_FILE_RE.fullmatch(value):
        raise PxeConfigurationError(f"{field_name} contains unsupported characters: {value}")


def validate_pxe_configuration(
    configuration: PxeConfiguration,
    existing_interface_ids: tuple[str, ...] = ("lan", "opt1", "opt2", "opt3", "opt4"),
    existing_networks: tuple[str, ...] = (),
) -> None:
    if not configuration.enabled:
        return
    enabled = [environment for environment in configuration.environments if environment.enabled]
    interfaces: set[str] = set()
    networks = [
        ("existing network", _valid_network(value, "existing network"))
        for value in existing_networks
        if value
    ]

    for environment in enabled:
        interface_key = environment.interface.lower()
        if not INTERFACE_ID_RE.fullmatch(environment.interface):
            raise PxeConfigurationError(f"{environment.section}.interface is invalid")
        if interface_key in interfaces:
            raise PxeConfigurationError(f"duplicate PXE scope/interface: {environment.interface}")
        interfaces.add(interface_key)
        if existing_interface_ids and interface_key not in {item.lower() for item in existing_interface_ids}:
            raise PxeConfigurationError(
                f"{environment.section}.interface is not in the supported interface list"
            )
        if "\n" in environment.description or "\r" in environment.description:
            raise PxeConfigurationError(f"{environment.section}.description cannot contain newlines")
        if environment.network_boot_enabled:
            if not environment.next_server:
                raise PxeConfigurationError(f"{environment.section}.next_server is required")
            _valid_ip(environment.next_server, f"{environment.section}.next_server")
            if not (
                environment.boot_filename
                or environment.bios_filename
                or environment.uefi_32_filename
                or environment.uefi_64_filename
                or environment.uefi_32_arm_filename
                or environment.uefi_64_arm_filename
                or environment.http_boot_url
            ):
                raise PxeConfigurationError(f"{environment.section}: at least one boot filename is required")
        if environment.http_boot_url and not environment.http_boot_url.lower().startswith(("http://", "https://")):
            raise PxeConfigurationError(f"{environment.section}.http_boot_url must be HTTP or HTTPS")
        for field_name, value in (
            ("boot_filename", environment.boot_filename),
            ("bios_filename", environment.bios_filename),
            ("uefi_32_filename", environment.uefi_32_filename),
            ("uefi_64_filename", environment.uefi_64_filename),
            ("uefi_32_arm_filename", environment.uefi_32_arm_filename),
            ("uefi_64_arm_filename", environment.uefi_64_arm_filename),
            ("root_path", environment.root_path),
        ):
            _validate_file_value(value, f"{environment.section}.{field_name}")
        if environment.tftp_server:
            _valid_ip(environment.tftp_server, f"{environment.section}.tftp_server")
        if environment.gateway:
            _valid_ip(environment.gateway, f"{environment.section}.gateway")
        for dns in environment.dns_servers:
            _valid_ip(dns, f"{environment.section}.dns_servers")
        if environment.lease_time is not None and environment.lease_time < 60:
            raise PxeConfigurationError(f"{environment.section}.lease_time must be at least 60 seconds")
        if environment.max_lease_time is not None and environment.max_lease_time < 60:
            raise PxeConfigurationError(f"{environment.section}.max_lease_time must be at least 60 seconds")
        if bool(environment.dhcp_start) != bool(environment.dhcp_end):
            raise PxeConfigurationError(f"{environment.section}: DHCP start/end must be supplied together")
        if environment.dhcp_start and environment.dhcp_end:
            start = _valid_ip(environment.dhcp_start, f"{environment.section}.dhcp_start")
            end = _valid_ip(environment.dhcp_end, f"{environment.section}.dhcp_end")
            if int(start) > int(end):
                raise PxeConfigurationError(f"{environment.section}: DHCP start is after DHCP end")
            network = ipaddress.ip_network(str(start) + "/24", strict=False)
            if end not in network:
                raise PxeConfigurationError(f"{environment.section}: DHCP range is not in a single /24")
            for name, other in networks:
                if network.overlaps(other):
                    raise PxeConfigurationError(f"{environment.section} DHCP range overlaps {name}: {network}")
            networks.append((environment.section, network))
        seen_options: set[int] = set()
        for option in environment.custom_options:
            if not 1 <= option.number <= 254:
                raise PxeConfigurationError(f"{option.section}.number must be between 1 and 254")
            if option.number in seen_options:
                raise PxeConfigurationError(f"{environment.section}: duplicate custom option {option.number}")
            seen_options.add(option.number)
            if option.number in {66, 67} and (
                environment.next_server or environment.boot_filename or environment.bios_filename
            ):
                raise PxeConfigurationError(
                    f"{option.section}: use built-in PXE fields instead of custom option {option.number}"
                )
            if not option.item_type or not option.value:
                raise PxeConfigurationError(f"{option.section}: item_type and value are required")

    server = configuration.server
    if server.enabled:
        if not server.package_name:
            raise PxeConfigurationError("pxe_server.package_name is required")
        if server.package_name.lower() != "tftpd":
            raise PxeConfigurationError("pxe_server.package_name must be tftpd for pfSense CE 2.8.1")
        if server.bind_ip:
            _valid_ip(server.bind_ip, "pxe_server.bind_ip")
        if server.max_block_size is not None and not 512 <= server.max_block_size <= 65464:
            raise PxeConfigurationError("pxe_server.max_block_size must be between 512 and 65464")
        for path in server.boot_files:
            file_path = Path(path)
            if not file_path.is_absolute():
                file_path = Path(__file__).resolve().parent.parent / file_path
            if not file_path.exists() or not file_path.is_file():
                raise PxeConfigurationError("pxe_server.boot_files does not exist: " + str(file_path))
        if server.bind_ip:
            for environment in enabled:
                if environment.next_server and environment.next_server != server.bind_ip:
                    raise PxeConfigurationError(
                        f"{environment.section}.next_server must match pxe_server.bind_ip when hosting PXE locally"
                    )
                if environment.tftp_server and environment.tftp_server != server.bind_ip:
                    raise PxeConfigurationError(
                        f"{environment.section}.tftp_server must match pxe_server.bind_ip when hosting PXE locally"
                    )
